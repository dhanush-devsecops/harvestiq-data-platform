"""Phase 5: Report generation (.csv, formatted .xlsx, and .txt executive summary)."""

from __future__ import annotations

import csv
import logging
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from scripts.checksums import FileChecksum
from scripts.config import (
    COMBINED_VIEW_NAME,
    PROJECT_ROOT,
    PipelinePaths,
    RECON_ERROR,
    RECON_MATCH,
    RECON_MISMATCH,
)
from scripts.file_discovery import DiscoveryResult
from scripts.reconciliation import ReconciliationReport
from scripts.source_inspection import InspectionSummary

# Palette for polished HarvestIQ Excel reporting.
NAVY = "1B365D"
SLATE = "2C5282"
LIGHT_BG = "F0F4F8"
ZEBRA_BG = "F8FAFC"
BORDER_GRAY = "CBD5E1"
GREEN_BG = "DCFCE7"
GREEN_FG = "166534"
RED_BG = "FEE2E2"
RED_FG = "991B1B"
AMBER_BG = "FEF3C7"
AMBER_FG = "92400E"
BLUE_BG = "DBEAFE"
BLUE_FG = "1E40AF"

CSV_REPORT_COLUMNS = (
    "Source Filename",
    "Worksheet Name",
    "Original Row Count",
    "Loaded Row Count",
    "Difference",
    "Loading Status",
    "Reconciliation Status",
    "Remarks",
    "Source Month",
    "File Format",
    "DuckDB Table",
    "Column Count",
    "Empty Rows Excluded",
    "SHA-256",
    "Load Timestamp (UTC)",
)


def _portable_path(path: Path) -> str:
    """Return a portable relative POSIX path without exposing local usernames."""
    try:
        return path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return path.name


def _thin_border() -> Border:
    side = Side(style="thin", color=BORDER_GRAY)
    return Border(left=side, right=side, top=side, bottom=side)


def _auto_fit_columns(ws, min_width: int = 12, max_width: int = 58) -> None:
    """Estimate readable column widths while capping verbose Remarks/SHA columns."""
    for col_cells in ws.columns:
        col_letter = get_column_letter(col_cells[0].column)
        longest = min_width
        for cell in col_cells:
            if cell.value is None:
                continue
            text = str(cell.value)
            # Ignore merged banner text stretching across many columns.
            if cell.row <= 2 and ws.max_column > 2 and len(text) > 45:
                continue
            for line in text.splitlines():
                longest = max(longest, len(line) + 3)
        ws.column_dimensions[col_letter].width = min(max(longest, min_width), max_width)


def _style_status_cell(cell, value: str) -> None:
    val = (value or "").upper()
    cell.alignment = Alignment(horizontal="center", vertical="center")
    if val == RECON_MATCH:
        cell.fill = PatternFill("solid", fgColor=GREEN_BG)
        cell.font = Font(name="Calibri", size=10, bold=True, color=GREEN_FG)
    elif val in {RECON_MISMATCH, RECON_ERROR, "FAILED"}:
        cell.fill = PatternFill("solid", fgColor=RED_BG)
        cell.font = Font(name="Calibri", size=10, bold=True, color=RED_FG)
    elif val in {"LOADED", "RELOADED_UNCHANGED"}:
        cell.fill = PatternFill("solid", fgColor=BLUE_BG)
        cell.font = Font(name="Calibri", size=10, bold=True, color=BLUE_FG)
    elif "WARN" in val:
        cell.fill = PatternFill("solid", fgColor=AMBER_BG)
        cell.font = Font(name="Calibri", size=10, bold=True, color=AMBER_FG)


def write_reconciliation_csv(
    report: ReconciliationReport,
    output_path: Path,
    logger: logging.Logger,
) -> None:
    """Write machine-readable CSV reconciliation report."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_REPORT_COLUMNS)
        writer.writeheader()
        for r in report.rows:
            writer.writerow(
                {
                    "Source Filename": r.source_filename,
                    "Worksheet Name": r.worksheet_name,
                    "Original Row Count": "" if r.original_row_count is None else r.original_row_count,
                    "Loaded Row Count": "" if r.loaded_row_count is None else r.loaded_row_count,
                    "Difference": "" if r.difference is None else r.difference,
                    "Loading Status": r.loading_status,
                    "Reconciliation Status": r.reconciliation_status,
                    "Remarks": r.remarks,
                    "Source Month": r.source_month,
                    "File Format": r.file_format,
                    "DuckDB Table": r.db_table_name,
                    "Column Count": r.column_count,
                    "Empty Rows Excluded": r.empty_rows_excluded,
                    "SHA-256": r.sha256,
                    "Load Timestamp (UTC)": r.load_timestamp_utc,
                }
            )
    logger.info("Report written | path=%s | rows=%d", output_path, len(report.rows))


def write_reconciliation_xlsx(
    report: ReconciliationReport,
    discovery: DiscoveryResult,
    inspection_summary: InspectionSummary,
    checksums: list[FileChecksum],
    source_integrity_ok: bool,
    run_id: str,
    db_path: Path,
    output_path: Path,
    logger: logging.Logger,
) -> None:
    """Write styled multi-sheet Excel reconciliation workbook."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    generated_utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
    wb = Workbook()
    border = _thin_border()

    # ------------------------------------------------------------------
    # Sheet 1: Reconciliation (primary deliverable table + final summary)
    # ------------------------------------------------------------------
    ws = wb.active
    ws.title = "Reconciliation"
    ws.views.sheetView[0].showGridLines = True

    last_col_letter = get_column_letter(len(CSV_REPORT_COLUMNS))
    ws.merge_cells(f"A1:{last_col_letter}1")
    ws["A1"] = "HarvestIQ – Week 2 Task 1: Monthly Transaction Load Reconciliation"
    ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor=NAVY)
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28

    ws.merge_cells(f"A2:{last_col_letter}2")
    ws["A2"] = (
        f"Run ID: {run_id}   |   Generated (UTC): {generated_utc}   |   "
        f"Database: {db_path.name}   |   Overall Status: "
        f"{'PASS - ALL MATCH' if (report.all_reconciled and source_integrity_ok) else 'ATTENTION REQUIRED'}"
    )
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color=NAVY)
    ws["A2"].fill = PatternFill("solid", fgColor=LIGHT_BG)
    ws["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 20

    header_row = 4
    for col_idx, col_name in enumerate(CSV_REPORT_COLUMNS, start=1):
        cell = ws.cell(row=header_row, column=col_idx, value=col_name)
        cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=SLATE)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    ws.row_dimensions[header_row].height = 26

    for idx, r in enumerate(report.rows, start=1):
        row_num = header_row + idx
        bg = ZEBRA_BG if idx % 2 == 0 else "FFFFFF"
        values = [
            r.source_filename,
            r.worksheet_name,
            r.original_row_count,
            r.loaded_row_count,
            r.difference,
            r.loading_status,
            r.reconciliation_status,
            r.remarks,
            r.source_month,
            r.file_format,
            r.db_table_name,
            r.column_count,
            r.empty_rows_excluded,
            r.sha256,
            r.load_timestamp_utc,
        ]
        for col_idx, val in enumerate(values, start=1):
            cell = ws.cell(row=row_num, column=col_idx, value=val)
            cell.font = Font(name="Calibri", size=10)
            cell.fill = PatternFill("solid", fgColor=bg)
            cell.border = border
            if col_idx in (3, 4, 5, 12, 13):
                cell.number_format = "#,##0"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_idx in (6, 7):
                _style_status_cell(cell, str(val or ""))
            elif col_idx in (2, 9, 10):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif col_idx == 8:
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[row_num].height = 24

    # Totals row directly beneath detail rows (explicit verified numeric totals).
    total_row = header_row + len(report.rows) + 1
    ws.cell(row=total_row, column=1, value="TOTAL").font = Font(name="Calibri", size=10, bold=True, color=NAVY)
    ws.cell(row=total_row, column=2, value=f"{len(report.rows)} files").alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(row=total_row, column=3, value=report.total_original_rows).number_format = "#,##0"
    ws.cell(row=total_row, column=4, value=report.total_loaded_rows).number_format = "#,##0"
    ws.cell(row=total_row, column=5, value=report.total_loaded_rows - report.total_original_rows).number_format = "#,##0"
    ws.cell(row=total_row, column=6, value=f"{report.files_successfully_loaded}/{report.source_files_discovered} OK")
    overall_label = RECON_MATCH if report.all_reconciled else RECON_MISMATCH
    ws.cell(row=total_row, column=7, value=overall_label)
    ws.cell(row=total_row, column=8, value="All original rows reconciled against DuckDB monthly tables")
    for col_idx in range(1, len(CSV_REPORT_COLUMNS) + 1):
        cell = ws.cell(row=total_row, column=col_idx)
        cell.fill = PatternFill("solid", fgColor=LIGHT_BG)
        cell.border = border
        if col_idx not in (7,):
            cell.font = Font(name="Calibri", size=10, bold=True, color=NAVY)
        if col_idx in (3, 4, 5):
            cell.alignment = Alignment(horizontal="right", vertical="center")
        elif col_idx == 6:
            cell.alignment = Alignment(horizontal="center", vertical="center")
    _style_status_cell(ws.cell(row=total_row, column=7), overall_label)
    ws.row_dimensions[total_row].height = 22

    # Final Summary block below the table.
    sum_start = total_row + 2
    ws.merge_cells(f"A{sum_start}:B{sum_start}")
    ws.cell(row=sum_start, column=1, value="Final Reconciliation Summary").font = Font(
        name="Calibri", size=11, bold=True, color="FFFFFF"
    )
    ws.cell(row=sum_start, column=1).fill = PatternFill("solid", fgColor=NAVY)
    ws.cell(row=sum_start, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.cell(row=sum_start, column=2).fill = PatternFill("solid", fgColor=NAVY)
    ws.row_dimensions[sum_start].height = 22

    summary_items = [
        ("Number of source files discovered", report.source_files_discovered),
        ("Number of files successfully loaded", report.files_successfully_loaded),
        ("Number of files with matching row counts", report.files_matching_row_counts),
        ("Number of files with mismatched row counts", report.files_mismatched_row_counts),
        ("Number of files with errors", report.files_with_errors),
        ("Total original transaction rows", report.total_original_rows),
        ("Total loaded transaction rows", report.total_loaded_rows),
        ("Source files unmodified (SHA-256 verified)", "YES" if source_integrity_ok else "NO"),
    ]
    for offset, (label, val) in enumerate(summary_items, start=1):
        rr = sum_start + offset
        lc = ws.cell(row=rr, column=1, value=label)
        vc = ws.cell(row=rr, column=2, value=val)
        lc.font = Font(name="Calibri", size=10, bold=True)
        vc.font = Font(name="Calibri", size=10, bold=True)
        lc.fill = PatternFill("solid", fgColor=ZEBRA_BG if offset % 2 == 0 else "FFFFFF")
        vc.fill = PatternFill("solid", fgColor=ZEBRA_BG if offset % 2 == 0 else "FFFFFF")
        lc.border = border
        vc.border = border
        lc.alignment = Alignment(horizontal="left", vertical="center")
        if isinstance(val, int):
            vc.number_format = "#,##0"
            vc.alignment = Alignment(horizontal="right", vertical="center")
        else:
            vc.alignment = Alignment(horizontal="center", vertical="center")
            if val == "YES":
                vc.fill = PatternFill("solid", fgColor=GREEN_BG)
                vc.font = Font(name="Calibri", size=10, bold=True, color=GREEN_FG)
            else:
                vc.fill = PatternFill("solid", fgColor=RED_BG)
                vc.font = Font(name="Calibri", size=10, bold=True, color=RED_FG)

    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A{header_row}:{last_col_letter}{header_row + len(report.rows)}"
    _auto_fit_columns(ws)
    ws.column_dimensions["H"].width = 48
    ws.column_dimensions["N"].width = 24
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0

    # ------------------------------------------------------------------
    # Sheet 2: Executive Summary
    # ------------------------------------------------------------------
    ws_exec = wb.create_sheet("Executive Summary")
    ws_exec.merge_cells("A1:B1")
    ws_exec["A1"] = "HarvestIQ Task 1 – Executive Summary & Inspection Notes"
    ws_exec["A1"].font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    ws_exec["A1"].fill = PatternFill("solid", fgColor=NAVY)
    ws_exec["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_exec.row_dimensions[1].height = 28

    exec_rows = [
        ("Run ID", run_id),
        ("Generated Timestamp (UTC)", generated_utc),
        ("Raw Source Directory", _portable_path(discovery.raw_dir)),
        ("Target DuckDB Database", _portable_path(db_path)),
        ("Combined Read-Only View", f"{COMBINED_VIEW_NAME} ({report.combined_view_row_count:,} rows)" if report.combined_view_row_count is not None else "Not built"),
        ("Observed Source Format", str(discovery.format_counts)),
        ("Format Discrepancy Note", "; ".join(discovery.warnings) if discovery.warnings else "None"),
        ("Schema Consistent Across All Files", "YES" if inspection_summary.schema_consistent else f"NO ({inspection_summary.schema_mismatches})"),
        ("Column Count", len(inspection_summary.reference_columns)),
        ("Original Column Names", ", ".join(inspection_summary.reference_columns)),
        ("Number of source files discovered", report.source_files_discovered),
        ("Number of files successfully loaded", report.files_successfully_loaded),
        ("Number of files with matching row counts", report.files_matching_row_counts),
        ("Number of files with mismatched row counts", report.files_mismatched_row_counts),
        ("Number of files with errors", report.files_with_errors),
        ("Total original transaction rows", report.total_original_rows),
        ("Total loaded transaction rows", report.total_loaded_rows),
        ("Duplicates Removed", "NO — preserved verbatim as received"),
        ("Business Data Cleaning Applied", "NO — raw values stored as VARCHAR"),
        ("Source Files Unmodified (SHA-256)", "VERIFIED" if source_integrity_ok else "FAILED"),
    ]
    ws_exec.cell(row=3, column=1, value="Metric / Attribute").font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    ws_exec.cell(row=3, column=2, value="Value").font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    for c in (1, 2):
        ws_exec.cell(row=3, column=c).fill = PatternFill("solid", fgColor=SLATE)
        ws_exec.cell(row=3, column=c).border = border
        ws_exec.cell(row=3, column=c).alignment = Alignment(horizontal="left", vertical="center")
    for idx, (label, val) in enumerate(exec_rows, start=4):
        c1 = ws_exec.cell(row=idx, column=1, value=label)
        c2 = ws_exec.cell(row=idx, column=2, value=val)
        c1.font = Font(name="Calibri", size=10, bold=True)
        c2.font = Font(name="Calibri", size=10)
        bg = ZEBRA_BG if idx % 2 == 0 else "FFFFFF"
        c1.fill = PatternFill("solid", fgColor=bg)
        c2.fill = PatternFill("solid", fgColor=bg)
        c1.border = border
        c2.border = border
        c2.alignment = Alignment(horizontal="right" if isinstance(val, int) else "left", vertical="center", wrap_text=True)
        if isinstance(val, int):
            c2.number_format = "#,##0"
    ws_exec.column_dimensions["A"].width = 38
    ws_exec.column_dimensions["B"].width = 82

    # ------------------------------------------------------------------
    # Sheet 3: Source Checksums
    # ------------------------------------------------------------------
    ws_chk = wb.create_sheet("Source Checksums")
    chk_headers = ("Source Filename", "Format", "Size (Bytes)", "SHA-256", "Source Last Modified (UTC)", "Checksum Computed (UTC)")
    for col_idx, name in enumerate(chk_headers, start=1):
        cell = ws_chk.cell(row=1, column=col_idx, value=name)
        cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=SLATE)
        cell.border = border
        cell.alignment = Alignment(horizontal="center", vertical="center")
    for idx, rec in enumerate(checksums, start=2):
        vals = (
            rec.source_filename,
            rec.file_format,
            rec.file_size_bytes,
            rec.sha256,
            rec.source_last_modified_utc,
            rec.checksum_timestamp_utc,
        )
        for col_idx, val in enumerate(vals, start=1):
            cell = ws_chk.cell(row=idx, column=col_idx, value=val)
            cell.font = Font(name="Calibri", size=10)
            cell.border = border
            cell.fill = PatternFill("solid", fgColor=ZEBRA_BG if idx % 2 == 0 else "FFFFFF")
            if col_idx == 3:
                cell.number_format = "#,##0"
                cell.alignment = Alignment(horizontal="right", vertical="center")
    ws_chk.freeze_panes = "A2"
    _auto_fit_columns(ws_chk, max_width=70)

    # ------------------------------------------------------------------
    # Sheet 4: Inspection Profile (non-PII structural observations only)
    # ------------------------------------------------------------------
    ws_prof = wb.create_sheet("Inspection Profile")
    prof_headers = (
        "Source Filename",
        "Container",
        "Encoding",
        "Delimiter",
        "Columns",
        "Raw Data Rows",
        "Empty Rows Excluded",
        "Blank Raw Lines",
        "Transaction Rows",
        "Ragged Rows",
        "Exact Duplicate Rows (Preserved)",
        "Columns With Empty Cells",
    )
    for col_idx, name in enumerate(prof_headers, start=1):
        cell = ws_prof.cell(row=1, column=col_idx, value=name)
        cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=SLATE)
        cell.border = border
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws_prof.row_dimensions[1].height = 28

    for idx, insp in enumerate(inspection_summary.inspections, start=2):
        empty_summary = ", ".join(f"{k}:{v}" for k, v in insp.empty_cell_counts.items()) or "None"
        vals = (
            insp.filename,
            insp.detected_container,
            insp.encoding or "N/A",
            repr(insp.delimiter) if insp.delimiter else "N/A",
            insp.column_count,
            insp.raw_data_lines_or_rows,
            insp.empty_rows_excluded,
            insp.blank_raw_lines,
            insp.transaction_row_count,
            insp.ragged_row_count,
            insp.exact_duplicate_row_count,
            empty_summary,
        )
        for col_idx, val in enumerate(vals, start=1):
            cell = ws_prof.cell(row=idx, column=col_idx, value=val)
            cell.font = Font(name="Calibri", size=10)
            cell.border = border
            cell.fill = PatternFill("solid", fgColor=ZEBRA_BG if idx % 2 == 0 else "FFFFFF")
            if isinstance(val, int):
                cell.number_format = "#,##0"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_idx == 12:
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws_prof.freeze_panes = "A2"
    _auto_fit_columns(ws_prof, max_width=56)

    wb.save(output_path)
    logger.info("Report written | path=%s | sheets=%s", output_path, wb.sheetnames)


def write_summary_txt(
    report: ReconciliationReport,
    discovery: DiscoveryResult,
    inspection_summary: InspectionSummary,
    paths: PipelinePaths,
    source_integrity_ok: bool,
    integrity_issues: list[str],
    run_id: str,
    logger: logging.Logger,
) -> None:
    """Write human-readable executive summary to reports/Task1_Summary.txt."""
    paths.summary_txt.parent.mkdir(parents=True, exist_ok=True)
    generated_utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
    total_exact_dups = sum(i.exact_duplicate_row_count for i in inspection_summary.inspections)

    lines: list[str] = [
        "================================================================================",
        "HARVESTIQ - WEEK 2 TASK 1: MONTHLY TRANSACTION LOADING & RECONCILIATION SUMMARY",
        "================================================================================",
        f"Run ID                 : {run_id}",
        f"Generated (UTC)        : {generated_utc}",
        f"Source Directory       : {_portable_path(discovery.raw_dir)}",
        f"DuckDB Database        : {_portable_path(paths.db_path)}",
        f"Checksums File         : {_portable_path(paths.checksums_csv)}",
        f"Overall Status         : {'PASS - ALL MATCH' if (report.all_reconciled and source_integrity_ok) else 'ATTENTION REQUIRED'}",
        "",
        "1. SOURCE FORMAT & STRUCTURE INSPECTION",
        "--------------------------------------------------------------------------------",
        f"Observed File Formats  : {discovery.format_counts}",
    ]
    if discovery.warnings:
        for w in discovery.warnings:
            lines.append(f"Note                   : {w}")
    lines.extend(
        [
            f"Schema Consistent      : {'YES' if inspection_summary.schema_consistent else 'NO'}",
            f"Column Count           : {len(inspection_summary.reference_columns)}",
            f"Columns (original)     : {', '.join(inspection_summary.reference_columns)}",
            f"Empty Rows Excluded    : {sum(i.empty_rows_excluded for i in inspection_summary.inspections)}",
            f"Exact Duplicate Rows   : {total_exact_dups} (preserved verbatim; NOT removed)",
            "",
            "2. FILE-BY-FILE ROW-COUNT RECONCILIATION",
            "--------------------------------------------------------------------------------",
            f"{'Source Filename':<22} {'Worksheet':<11} {'Original':>9} {'Loaded':>9} {'Diff':>6} {'Load Status':<19} {'Recon':<8} {'DuckDB Table'}",
            "-" * 112,
        ]
    )

    for r in report.rows:
        orig_s = "N/A" if r.original_row_count is None else f"{r.original_row_count:,}"
        load_s = "N/A" if r.loaded_row_count is None else f"{r.loaded_row_count:,}"
        diff_s = "N/A" if r.difference is None else f"{r.difference:,}"
        lines.append(
            f"{r.source_filename:<22} {r.worksheet_name:<11} {orig_s:>9} {load_s:>9} {diff_s:>6} "
            f"{r.loading_status:<19} {r.reconciliation_status:<8} {r.db_table_name}"
        )

    lines.extend(
        [
            "-" * 112,
            f"{'TOTAL':<22} {'':<11} {report.total_original_rows:>9,} {report.total_loaded_rows:>9,} "
            f"{(report.total_loaded_rows - report.total_original_rows):>6,}",
            "",
            "3. FINAL SUMMARY",
            "--------------------------------------------------------------------------------",
            f"Number of source files discovered          : {report.source_files_discovered}",
            f"Number of files successfully loaded        : {report.files_successfully_loaded}",
            f"Number of files with matching row counts   : {report.files_matching_row_counts}",
            f"Number of files with mismatched row counts : {report.files_mismatched_row_counts}",
            f"Number of files with errors                : {report.files_with_errors}",
            f"Total original transaction rows            : {report.total_original_rows:,}",
            f"Total loaded transaction rows              : {report.total_loaded_rows:,}",
            f"Combined View ({COMBINED_VIEW_NAME})       : "
            + (
                f"{report.combined_view_row_count:,} rows (match={report.combined_view_matches_total})"
                if report.combined_view_row_count is not None
                else "Not created"
            ),
            f"Source Files Unmodified (SHA-256 verified) : {'YES' if source_integrity_ok else 'NO'}",
        ]
    )

    if integrity_issues:
        lines.append("Integrity Issues:")
        for issue in integrity_issues:
            lines.append(f"  - {issue}")

    lines.extend(
        [
            "",
            "4. DATA PRESERVATION & SCOPE COMPLIANCE",
            "--------------------------------------------------------------------------------",
            "- Original source files in data/raw/ were opened read-only and verified via SHA-256.",
            "- Original column names and raw values stored verbatim as VARCHAR in DuckDB.",
            "- Traceability metadata added with '_' prefix (_source_filename, _source_worksheet,",
            "  _source_month, _source_row_number, _source_sha256, _load_timestamp_utc).",
            "- Each month is stored in its own DuckDB table (raw_transactions_YYYY_MM).",
            "- Rerunning performs atomic staging-table replacement per month (zero duplicates).",
            "- Out-of-scope tasks NOT performed: anonymization, unit conversion, cleaning,",
            "  deduplication, patti-to-trader matching, business validation, dashboarding.",
            "- Sensitive/personal transaction values are excluded from logs/loading.log and errors.log.",
            "",
            "5. RERUN INSTRUCTIONS",
            "--------------------------------------------------------------------------------",
            "  python scripts/run_task1.py                 # Full pipeline (safe to rerun)",
            "  python scripts/run_task1.py --inspect-only  # Read-only Phase 1 inspection",
            "  python scripts/run_task1.py --verify-only   # Verify checksums & DuckDB counts",
            "================================================================================",
        ]
    )

    paths.summary_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info("Report written | path=%s", paths.summary_txt)
