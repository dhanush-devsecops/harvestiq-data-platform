"""Phase 4: Independent row-count reconciliation between raw source files and DuckDB."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import duckdb

from scripts.config import (
    COMBINED_VIEW_NAME,
    RECON_ERROR,
    RECON_MATCH,
    RECON_MISMATCH,
    STATUS_FAILED,
    STATUS_LOADED,
    STATUS_RELOADED,
)
from scripts.database import query_table_row_count, table_exists
from scripts.loader import FileLoadResult
from scripts.source_inspection import FileInspection, count_source_transaction_rows


@dataclass
class ReconciliationRow:
    """Reconciliation record for one monthly source file."""

    source_filename: str
    source_month: str
    file_format: str
    worksheet_name: str
    db_table_name: str
    column_count: int
    empty_rows_excluded: int
    original_row_count: int | None
    loaded_row_count: int | None
    difference: int | None
    loading_status: str
    reconciliation_status: str
    sha256: str
    load_timestamp_utc: str
    remarks: str


@dataclass
class ReconciliationReport:
    """Complete reconciliation dataset plus summary totals."""

    rows: list[ReconciliationRow] = field(default_factory=list)
    source_files_discovered: int = 0
    files_successfully_loaded: int = 0
    files_matching_row_counts: int = 0
    files_mismatched_row_counts: int = 0
    files_with_errors: int = 0
    total_original_rows: int = 0
    total_loaded_rows: int = 0
    combined_view_row_count: int | None = None
    combined_view_matches_total: bool | None = None

    @property
    def all_reconciled(self) -> bool:
        return (
            self.source_files_discovered > 0
            and self.files_with_errors == 0
            and self.files_mismatched_row_counts == 0
            and self.files_matching_row_counts == self.source_files_discovered
            and self.total_original_rows == self.total_loaded_rows
        )


def reconcile_loads(
    conn: duckdb.DuckDBPyConnection,
    inspections: list[FileInspection],
    load_results: list[FileLoadResult],
    logger: logging.Logger,
    combined_view_built: bool = False,
) -> ReconciliationReport:
    """Independently recount every source file and compare against DuckDB tables."""
    inspection_by_file = {i.filename: i for i in inspections}
    report = ReconciliationReport(source_files_discovered=len(inspections))

    for load_res in load_results:
        inspection = inspection_by_file[load_res.source_filename]
        worksheet_label = load_res.worksheet_name or inspection.selected_worksheet or "UNKNOWN"

        original_count: int | None = None
        loaded_count: int | None = None
        difference: int | None = None
        recon_status: str
        remark_parts: list[str] = [load_res.remarks] if load_res.remarks else []

        # Step 1: Independently recount transaction rows from the original file.
        if inspection.error is None:
            try:
                original_count = count_source_transaction_rows(inspection)
            except Exception as exc:
                err = f"Source recount failed ({type(exc).__name__}: {exc})"
                logger.error("Reconciliation error | file=%s | %s", load_res.source_filename, err)
                remark_parts.append(err)

        # Step 2: Query DuckDB directly for the loaded row count of that monthly table.
        if load_res.loading_status in {STATUS_LOADED, STATUS_RELOADED}:
            try:
                if table_exists(conn, load_res.db_table_name):
                    loaded_count = query_table_row_count(conn, load_res.db_table_name)
                else:
                    err = f"Loaded DuckDB table missing: {load_res.db_table_name}"
                    logger.error("Reconciliation error | file=%s | %s", load_res.source_filename, err)
                    remark_parts.append(err)
            except Exception as exc:
                err = f"DuckDB count query failed ({type(exc).__name__}: {exc})"
                logger.error("Reconciliation error | file=%s | %s", load_res.source_filename, err)
                remark_parts.append(err)

        # Step 3: Compare original and loaded counts without silently hiding errors.
        if load_res.loading_status == STATUS_FAILED or original_count is None or loaded_count is None:
            recon_status = RECON_ERROR
            report.files_with_errors += 1
        else:
            difference = loaded_count - original_count
            if difference == 0:
                recon_status = RECON_MATCH
                report.files_matching_row_counts += 1
            else:
                recon_status = RECON_MISMATCH
                report.files_mismatched_row_counts += 1
                msg = (
                    f"Row-count mismatch: original={original_count}, "
                    f"loaded={loaded_count}, diff={difference}"
                )
                logger.error("Reconciliation MISMATCH | file=%s | %s", load_res.source_filename, msg)
                remark_parts.append(msg)

        if load_res.loading_status in {STATUS_LOADED, STATUS_RELOADED}:
            report.files_successfully_loaded += 1
        if original_count is not None:
            report.total_original_rows += original_count
        if loaded_count is not None:
            report.total_loaded_rows += loaded_count

        logger.info(
            "Reconciliation | file=%s | table=%s | original=%s | loaded=%s | diff=%s | "
            "load_status=%s | recon_status=%s",
            load_res.source_filename,
            load_res.db_table_name,
            original_count,
            loaded_count,
            difference,
            load_res.loading_status,
            recon_status,
        )

        report.rows.append(
            ReconciliationRow(
                source_filename=load_res.source_filename,
                source_month=load_res.source_month or "",
                file_format=load_res.file_format,
                worksheet_name=worksheet_label,
                db_table_name=load_res.db_table_name,
                column_count=load_res.column_count,
                empty_rows_excluded=inspection.empty_rows_excluded,
                original_row_count=original_count,
                loaded_row_count=loaded_count,
                difference=difference,
                loading_status=load_res.loading_status,
                reconciliation_status=recon_status,
                sha256=load_res.sha256,
                load_timestamp_utc=load_res.load_timestamp_utc,
                remarks="; ".join(remark_parts),
            )
        )

    # Extra sanity check on the non-duplicating union view.
    if combined_view_built:
        try:
            view_rows = conn.execute(
                f'SELECT COUNT(*) FROM "{COMBINED_VIEW_NAME}"'
            ).fetchall()
            view_cnt = int(view_rows[0][0]) if view_rows else 0
            report.combined_view_row_count = view_cnt
            report.combined_view_matches_total = (view_cnt == report.total_loaded_rows)
            logger.info(
                "Combined view reconciliation | view=%s | view_rows=%d | sum_monthly_rows=%d | match=%s",
                COMBINED_VIEW_NAME,
                view_cnt,
                report.total_loaded_rows,
                report.combined_view_matches_total,
            )
        except Exception as exc:
            logger.error("Combined view check failed | error=%s: %s", type(exc).__name__, exc)

    logger.info(
        "Reconciliation summary | discovered=%d | loaded=%d | matched=%d | mismatched=%d | "
        "errors=%d | total_original=%d | total_loaded=%d",
        report.source_files_discovered,
        report.files_successfully_loaded,
        report.files_matching_row_counts,
        report.files_mismatched_row_counts,
        report.files_with_errors,
        report.total_original_rows,
        report.total_loaded_rows,
    )
    return report
