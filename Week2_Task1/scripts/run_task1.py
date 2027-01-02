"""CLI entry point for HarvestIQ Week 2 Task 1: Monthly Loading & Reconciliation.

Usage:
    python scripts/run_task1.py                 # Full pipeline (safe to rerun)
    python scripts/run_task1.py --inspect-only  # Read-only inspection only
    python scripts/run_task1.py --verify-only   # Verify checksums & DuckDB reconciliation
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

# Allow direct invocation (`python scripts/run_task1.py`) as well as `-m scripts.run_task1`.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.checksums import (
    compute_checksums,
    load_checksums_csv,
    save_checksums_csv,
    verify_source_integrity,
)
from scripts.config import (
    COMBINED_VIEW_NAME,
    DUCKDB_PATH,
    PipelinePaths,
    RAW_DIR,
    STATUS_FAILED,
    STATUS_LOADED,
    STATUS_RELOADED,
    setup_logging,
)
from scripts.database import (
    connect_duckdb,
    ensure_audit_table,
    list_monthly_tables,
    query_table_row_count,
    rebuild_combined_view,
    table_name_for_month,
)
from scripts.file_discovery import discover_source_files
from scripts.loader import load_all_monthly_files
from scripts.reconciliation import reconcile_loads
from scripts.reporting import (
    write_reconciliation_csv,
    write_reconciliation_xlsx,
    write_summary_txt,
)
from scripts.source_inspection import count_source_transaction_rows, inspect_source_files


def _print_inspection_summary(discovery, inspection_summary) -> None:
    print(f"Discovered {len(discovery.source_files)} supported file(s) in {discovery.raw_dir}")
    print(f"Format breakdown: {discovery.format_counts}")
    for w in discovery.warnings:
        print(f"NOTE: {w}")
    print(f"Schema consistent: {inspection_summary.schema_consistent} ({len(inspection_summary.reference_columns)} columns)")
    print(f"Columns: {', '.join(inspection_summary.reference_columns)}")
    print("-" * 92)
    print(f"{'Filename':<22} {'Format':<6} {'Worksheet':<11} {'Cols':>4} {'TxRows':>7} {'Empty':>5} {'Dups':>5} {'Error'}")
    print("-" * 92)
    for insp in inspection_summary.inspections:
        print(
            f"{insp.filename:<22} {insp.file_format:<6} {(insp.selected_worksheet or 'N/A'):<11} "
            f"{insp.column_count:>4} {insp.transaction_row_count:>7} {insp.empty_rows_excluded:>5} "
            f"{insp.exact_duplicate_row_count:>5} {insp.error or ''}"
        )
    print("-" * 92)
    print(f"TOTAL transaction rows across readable files: {inspection_summary.total_transaction_rows:,}")


def _run_verify_only(paths: PipelinePaths, logger) -> int:
    logger.info("=== VERIFY-ONLY START ===")
    if not paths.checksums_csv.exists():
        logger.error("Baseline checksum file not found: %s", paths.checksums_csv)
        print(f"ERROR: Baseline checksum file not found: {paths.checksums_csv}")
        return 1
    if not paths.db_path.exists():
        logger.error("DuckDB database not found: %s", paths.db_path)
        print(f"ERROR: DuckDB database not found: {paths.db_path}")
        return 1

    baseline = list(load_checksums_csv(paths.checksums_csv).values())
    ok_integrity, issues = verify_source_integrity(baseline, paths.raw_dir, logger)

    discovery = discover_source_files(paths.raw_dir, logger)
    inspection_summary = inspect_source_files(discovery.source_files, logger)

    conn = connect_duckdb(paths.db_path)
    all_match = ok_integrity
    total_src = 0
    total_db = 0
    try:
        tables = list_monthly_tables(conn)
        print(f"Source integrity verified: {ok_integrity}")
        for issue in issues:
            print(f"  INTEGRITY ISSUE: {issue}")
        print(f"DuckDB monthly tables found: {len(tables)}")
        print("-" * 80)
        print(f"{'Filename':<22} {'Table':<26} {'Source':>8} {'DuckDB':>8} {'Diff':>6} {'Status'}")
        print("-" * 80)
        for insp in inspection_summary.inspections:
            tbl = table_name_for_month(insp.table_suffix, insp.path.stem)
            src_cnt = count_source_transaction_rows(insp) if insp.error is None else None
            db_cnt = query_table_row_count(conn, tbl) if tbl in tables else None
            diff = (db_cnt - src_cnt) if (src_cnt is not None and db_cnt is not None) else None
            status = "MATCH" if diff == 0 else "MISMATCH/ERROR"
            if status != "MATCH":
                all_match = False
            total_src += src_cnt or 0
            total_db += db_cnt or 0
            print(
                f"{insp.filename:<22} {tbl:<26} {str(src_cnt):>8} {str(db_cnt):>8} "
                f"{str(diff):>6} {status}"
            )
        print("-" * 80)
        print(f"{'TOTAL':<49} {total_src:>8} {total_db:>8} {(total_db - total_src):>6}")
    finally:
        conn.close()

    logger.info("=== VERIFY-ONLY END | all_match=%s ===", all_match)
    return 0 if all_match else 1


def _run_full_pipeline(paths: PipelinePaths, inspect_only: bool, logger) -> int:
    run_id = datetime.now(timezone.utc).strftime("run_%Y%m%dT%H%M%SZ")
    logger.info("=== PIPELINE START | run_id=%s | inspect_only=%s ===", run_id, inspect_only)

    # Phase 1: Discover and inspect all source files read-only.
    discovery = discover_source_files(paths.raw_dir, logger)
    inspection_summary = inspect_source_files(discovery.source_files, logger)
    _print_inspection_summary(discovery, inspection_summary)

    if inspect_only:
        logger.info("=== INSPECT-ONLY END | run_id=%s ===", run_id)
        return 0 if not inspection_summary.failed_inspections else 1

    # Stop before loading if any file or worksheet is genuinely ambiguous.
    if discovery.has_ambiguities or inspection_summary.ambiguous_files:
        msg = (
            "Pipeline halted before loading due to structural ambiguity: "
            f"unexpected_files={discovery.unexpected_files}, "
            f"duplicate_months={discovery.duplicate_months}, "
            f"missing_month_labels={discovery.missing_month_labels}, "
            f"ambiguous_worksheets={inspection_summary.ambiguous_files}"
        )
        logger.error(msg)
        print(f"\nERROR: {msg}")
        return 2

    if not discovery.is_exact_expected_count:
        logger.error("Expected 12 monthly files, discovered %d.", len(discovery.source_files))
        print(f"\nERROR: Expected 12 monthly files, discovered {len(discovery.source_files)}.")
        return 2

    # Phase 2: Compute and save SHA-256 checksums for all original source files.
    checksum_records = compute_checksums(discovery.source_files, logger)
    save_checksums_csv(checksum_records, paths.checksums_csv, logger)
    checksums_by_file = {r.source_filename: r for r in checksum_records}

    # Phase 3 & 4: Load monthly tables into DuckDB and independently reconcile counts.
    conn = connect_duckdb(paths.db_path)
    try:
        ensure_audit_table(conn)
        load_results = load_all_monthly_files(
            conn=conn,
            inspections=inspection_summary.inspections,
            checksums_by_file=checksums_by_file,
            run_id=run_id,
            logger=logger,
        )

        loaded_tables = [
            r.db_table_name for r in load_results
            if r.loading_status in {STATUS_LOADED, STATUS_RELOADED}
        ]
        view_built, _ = rebuild_combined_view(conn, loaded_tables, logger)

        recon_report = reconcile_loads(
            conn=conn,
            inspections=inspection_summary.inspections,
            load_results=load_results,
            logger=logger,
            combined_view_built=view_built,
        )
    finally:
        conn.close()

    # Post-load check: confirm zero original files in data/raw/ changed.
    source_integrity_ok, integrity_issues = verify_source_integrity(
        checksum_records, paths.raw_dir, logger
    )

    # Phase 5: Generate all required reports.
    write_reconciliation_csv(recon_report, paths.reconciliation_csv, logger)
    write_reconciliation_xlsx(
        report=recon_report,
        discovery=discovery,
        inspection_summary=inspection_summary,
        checksums=checksum_records,
        source_integrity_ok=source_integrity_ok,
        run_id=run_id,
        db_path=paths.db_path,
        output_path=paths.reconciliation_xlsx,
        logger=logger,
    )
    write_summary_txt(
        report=recon_report,
        discovery=discovery,
        inspection_summary=inspection_summary,
        paths=paths,
        source_integrity_ok=source_integrity_ok,
        integrity_issues=integrity_issues,
        run_id=run_id,
        logger=logger,
    )

    print("\n=== FINAL RECONCILIATION SUMMARY ===")
    print(f"Run ID                                     : {run_id}")
    print(f"Source files discovered                    : {recon_report.source_files_discovered}")
    print(f"Files successfully loaded                  : {recon_report.files_successfully_loaded}")
    print(f"Files with matching row counts             : {recon_report.files_matching_row_counts}")
    print(f"Files with mismatched row counts           : {recon_report.files_mismatched_row_counts}")
    print(f"Files with errors                          : {recon_report.files_with_errors}")
    print(f"Total original transaction rows            : {recon_report.total_original_rows:,}")
    print(f"Total loaded transaction rows              : {recon_report.total_loaded_rows:,}")
    if recon_report.combined_view_row_count is not None:
        print(
            f"Combined view ({COMBINED_VIEW_NAME})       : "
            f"{recon_report.combined_view_row_count:,} (match={recon_report.combined_view_matches_total})"
        )
    print(f"Original source files unmodified (SHA-256) : {source_integrity_ok}")

    failed_any = any(r.loading_status == STATUS_FAILED for r in load_results)
    success = recon_report.all_reconciled and source_integrity_ok and not failed_any
    logger.info(
        "=== PIPELINE END | run_id=%s | success=%s | source_integrity=%s ===",
        run_id,
        success,
        source_integrity_ok,
    )
    return 0 if success else 1


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="HarvestIQ Week 2 Task 1: Load and reconcile 12 monthly transaction files."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--inspect-only",
        action="store_true",
        help="Run Phase 1 read-only inspection only without writing to DuckDB.",
    )
    mode.add_argument(
        "--verify-only",
        action="store_true",
        help="Verify baseline SHA-256 checksums and DuckDB monthly table row counts.",
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=RAW_DIR,
        help="Override raw source directory (default: data/raw/).",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DUCKDB_PATH,
        help="Override DuckDB database path (default: data/working/harvestiq_transactions.duckdb).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    paths = PipelinePaths(raw_dir=args.raw_dir, db_path=args.db_path)
    logger = setup_logging(paths)
    try:
        if args.verify_only:
            return _run_verify_only(paths, logger)
        return _run_full_pipeline(paths, inspect_only=args.inspect_only, logger=logger)
    except Exception as exc:
        logger.exception("Unhandled pipeline failure | %s: %s", type(exc).__name__, exc)
        print(f"FATAL ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
