"""Phase 1b: Read-only source inspection for CSV and Excel transaction files.

Captures structural metadata and non-PII diagnostic metrics only (never logs
personal identifiers, names, mobile numbers, or individual transaction rows).
"""

from __future__ import annotations

import csv
import io
import logging
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from scripts.config import (
    CSV_WORKSHEET_LABEL,
    DATE_FORMAT_PATTERNS,
    DEFAULT_CSV_ENCODINGS,
    SUMMARY_SHEET_KEYWORDS,
    TRANSACTION_SHEET_KEYWORDS,
)
from scripts.file_discovery import DiscoveredFile

ZIP_MAGIC = b"PK\x03\x04"
OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
NUMERIC_RE = re.compile(r"^-?\d+(\.\d+)?$")


@dataclass
class FileInspection:
    """Structural inspection results for one source file."""

    filename: str
    path: Path
    file_format: str  # "CSV" or "EXCEL"
    detected_container: str  # "CSV_TEXT", "XLSX_ZIP", "XLS_OLE", or "UNKNOWN"
    encoding: str | None
    delimiter: str | None
    source_month: str | None
    table_suffix: str | None
    all_worksheets: list[str] = field(default_factory=list)
    selected_worksheet: str | None = None
    worksheet_ambiguous: bool = False
    header_row_number: int = 1
    columns: list[str] = field(default_factory=list)
    column_count: int = 0
    inferred_raw_patterns: dict[str, str] = field(default_factory=dict)
    raw_data_lines_or_rows: int = 0
    empty_rows_excluded: int = 0
    blank_raw_lines: int = 0
    transaction_row_count: int = 0
    ragged_row_count: int = 0
    empty_cell_counts: dict[str, int] = field(default_factory=dict)
    exact_duplicate_row_count: int = 0
    date_format_counts: dict[str, dict[str, int]] = field(default_factory=dict)
    error: str | None = None


@dataclass
class InspectionSummary:
    """Cross-file inspection rollup checking schema consistency and ambiguities."""

    inspections: list[FileInspection] = field(default_factory=list)
    reference_columns: list[str] = field(default_factory=list)
    schema_consistent: bool = True
    schema_mismatches: list[str] = field(default_factory=list)
    ambiguous_files: list[str] = field(default_factory=list)
    failed_inspections: list[str] = field(default_factory=list)

    @property
    def total_transaction_rows(self) -> int:
        return sum(i.transaction_row_count for i in self.inspections if i.error is None)


def _detect_container(path: Path) -> str:
    """Inspect magic bytes to distinguish text CSV from binary Excel formats."""
    with path.open("rb") as fh:
        magic = fh.read(8)
    if magic.startswith(ZIP_MAGIC):
        return "XLSX_ZIP"
    if magic.startswith(OLE_MAGIC):
        return "XLS_OLE"
    return "CSV_TEXT"


def _detect_csv_encoding(raw_bytes: bytes) -> str:
    """Pick the first valid encoding among expected UTF-8/CP1252 candidates."""
    for enc in DEFAULT_CSV_ENCODINGS:
        try:
            raw_bytes.decode(enc)
            return enc
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("csv", raw_bytes[:32], 0, 1, "Unable to decode CSV with supported encodings")


def _cell_is_empty(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str):
        return val.strip() == ""
    return False


def _classify_column_pattern(values: list[str]) -> str:
    """Summarize observed raw string value pattern for a column (non-PII)."""
    non_empty = [v.strip() for v in values if v.strip() != ""]
    if not non_empty:
        return "ALL_EMPTY"

    int_count = sum(1 for v in non_empty if re.fullmatch(r"-?\d+", v))
    num_count = sum(1 for v in non_empty if NUMERIC_RE.fullmatch(v))
    if int_count == len(non_empty):
        return "INTEGER_STR"
    if num_count == len(non_empty):
        return "NUMERIC_MIXED_INT_FLOAT_STR"

    date_hits = 0
    for v in non_empty:
        if any(pat.fullmatch(v) for _, pat in DATE_FORMAT_PATTERNS):
            date_hits += 1
    if date_hits == len(non_empty):
        return "DATE_STR_MIXED_FORMATS"
    if num_count > 0:
        return "MIXED_NUMERIC_AND_TEXT_STR"
    return "TEXT_STR"


def _count_date_patterns(values: list[str]) -> dict[str, int]:
    """Count recognized date format patterns inside a column without recording values."""
    counts: Counter[str] = Counter()
    for v in values:
        s = v.strip()
        if not s:
            counts["<EMPTY>"] += 1
            continue
        matched = False
        for label, pat in DATE_FORMAT_PATTERNS:
            if pat.fullmatch(s):
                counts[label] += 1
                matched = True
                break
        if not matched:
            counts["OTHER"] += 1
    return dict(counts)


def _profile_rows(
    inspection: FileInspection,
    headers: list[str],
    non_empty_rows: list[list[str]],
) -> None:
    """Compute non-PII column patterns, empty counts, duplicates, and date formats."""
    col_count = len(headers)
    col_values: list[list[str]] = [[] for _ in range(col_count)]
    empty_counts = {h: 0 for h in headers}
    seen_rows: set[tuple[str, ...]] = set()
    dup_count = 0
    ragged = 0

    for row in non_empty_rows:
        if len(row) != col_count:
            ragged += 1
        row_tuple = tuple(row)
        if row_tuple in seen_rows:
            dup_count += 1
        else:
            seen_rows.add(row_tuple)

        for idx, col_name in enumerate(headers):
            val = row[idx] if idx < len(row) else ""
            col_values[idx].append(val)
            if val.strip() == "":
                empty_counts[col_name] += 1

    inspection.ragged_row_count = ragged
    inspection.exact_duplicate_row_count = dup_count
    inspection.empty_cell_counts = {k: v for k, v in empty_counts.items() if v > 0}
    for idx, col_name in enumerate(headers):
        pattern = _classify_column_pattern(col_values[idx])
        inspection.inferred_raw_patterns[col_name] = pattern
        if "DATE" in col_name.upper():
            inspection.date_format_counts[col_name] = _count_date_patterns(col_values[idx])


def _inspect_csv(item: DiscoveredFile, inspection: FileInspection) -> FileInspection:
    raw_bytes = item.path.read_bytes()
    encoding = _detect_csv_encoding(raw_bytes)
    text = raw_bytes.decode(encoding)

    # Sniff delimiter safely from header sample; default to comma if ambiguous.
    sample = "\n".join(text.splitlines()[:10])
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ","

    inspection.encoding = encoding
    inspection.delimiter = delimiter
    inspection.all_worksheets = [CSV_WORKSHEET_LABEL]
    inspection.selected_worksheet = CSV_WORKSHEET_LABEL
    inspection.blank_raw_lines = sum(1 for ln in text.splitlines() if ln.strip() == "")

    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    rows = list(reader)
    if not rows:
        inspection.error = "CSV file is completely empty (no header row)."
        return inspection

    headers = rows[0]
    data_rows = rows[1:]
    inspection.header_row_number = 1
    inspection.columns = headers
    inspection.column_count = len(headers)
    inspection.raw_data_lines_or_rows = len(data_rows)

    non_empty_rows: list[list[str]] = []
    empty_rows = 0
    for row in data_rows:
        if all(cell.strip() == "" for cell in row):
            empty_rows += 1
        else:
            non_empty_rows.append(row)

    inspection.empty_rows_excluded = empty_rows
    inspection.transaction_row_count = len(non_empty_rows)
    _profile_rows(inspection, headers, non_empty_rows)
    return inspection


def _score_excel_sheet(sheet_name: str, row_count: int, col_count: int) -> int:
    """Rank worksheets to detect obvious single transaction sheets vs ambiguity."""
    lower = sheet_name.lower()
    score = 0
    if any(k in lower for k in TRANSACTION_SHEET_KEYWORDS):
        score += 5
    if any(k in lower for k in SUMMARY_SHEET_KEYWORDS):
        score -= 5
    if row_count >= 2 and col_count >= 3:
        score += 2
    return score


def _inspect_excel(item: DiscoveredFile, inspection: FileInspection) -> FileInspection:
    if item.extension == ".xls":
        inspection.error = (
            "Legacy .xls binary format requires xlrd, which is not installed."
        )
        return inspection

    wb = load_workbook(item.path, read_only=True, data_only=True)
    try:
        sheet_names = list(wb.sheetnames)
        inspection.all_worksheets = sheet_names
        if not sheet_names:
            inspection.error = "Excel workbook contains no worksheets."
            return inspection

        if len(sheet_names) == 1:
            selected = sheet_names[0]
        else:
            # Inspect candidate sheets to see if exactly one is clearly the transaction sheet.
            candidates: list[tuple[str, int, int, int]] = []
            for sname in sheet_names:
                ws = wb[sname]
                non_empty_cnt = 0
                max_cols = 0
                for row in ws.iter_rows(values_only=True):
                    if any(not _cell_is_empty(v) for v in row):
                        non_empty_cnt += 1
                        max_cols = max(max_cols, sum(1 for v in row if not _cell_is_empty(v)))
                if non_empty_cnt > 0:
                    candidates.append((sname, non_empty_cnt, max_cols, _score_excel_sheet(sname, non_empty_cnt, max_cols)))

            positive = [c for c in candidates if c[3] > 0]
            if len(positive) == 1:
                selected = positive[0][0]
            elif len(candidates) == 1:
                selected = candidates[0][0]
            else:
                inspection.worksheet_ambiguous = True
                inspection.error = (
                    f"Ambiguous worksheets in Excel workbook: {sheet_names}. "
                    "Clarification required before loading."
                )
                return inspection

        inspection.selected_worksheet = selected
        ws = wb[selected]
        header_row_idx: int | None = None
        headers: list[str] = []
        non_empty_rows: list[list[str]] = []
        empty_rows = 0
        raw_after_header = 0

        for idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
            row_strs = ["" if v is None else str(v) for v in row]
            is_empty = all(s.strip() == "" for s in row_strs)
            if header_row_idx is None:
                if is_empty:
                    continue
                header_row_idx = idx
                headers = row_strs
                continue
            raw_after_header += 1
            if is_empty:
                empty_rows += 1
            else:
                non_empty_rows.append(row_strs[: len(headers)] if len(row_strs) > len(headers) else row_strs)

        if header_row_idx is None:
            inspection.error = f"Selected worksheet '{selected}' contains no header row."
            return inspection

        # Trim trailing completely-empty unnamed Excel header columns.
        while headers and headers[-1].strip() == "":
            headers.pop()
            non_empty_rows = [r[: len(headers)] for r in non_empty_rows]

        inspection.header_row_number = header_row_idx
        inspection.columns = headers
        inspection.column_count = len(headers)
        inspection.raw_data_lines_or_rows = raw_after_header
        inspection.empty_rows_excluded = empty_rows
        inspection.transaction_row_count = len(non_empty_rows)
        _profile_rows(inspection, headers, non_empty_rows)
        return inspection
    finally:
        wb.close()


def count_source_transaction_rows(inspection: FileInspection) -> int:
    """Independently recount non-empty transaction rows using stdlib csv / openpyxl.

    Used during reconciliation so source counts are never taken from Pandas itself.
    """
    if inspection.file_format == "CSV":
        raw_bytes = inspection.path.read_bytes()
        encoding = inspection.encoding or _detect_csv_encoding(raw_bytes)
        delimiter = inspection.delimiter or ","
        text = raw_bytes.decode(encoding)
        reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
        rows = iter(reader)
        try:
            next(rows)  # skip header row
        except StopIteration:
            return 0
        return sum(1 for row in rows if any(cell.strip() != "" for cell in row))

    if inspection.file_format == "EXCEL":
        if not inspection.selected_worksheet:
            raise ValueError(f"No worksheet selected for {inspection.filename}")
        wb = load_workbook(inspection.path, read_only=True, data_only=True)
        try:
            ws = wb[inspection.selected_worksheet]
            count = 0
            for idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
                if idx <= inspection.header_row_number:
                    continue
                if any(not _cell_is_empty(v) for v in row):
                    count += 1
            return count
        finally:
            wb.close()

    raise ValueError(f"Unsupported file format: {inspection.file_format}")


def inspect_source_files(
    discovered_files: list[DiscoveredFile],
    logger: logging.Logger,
) -> InspectionSummary:
    """Inspect every discovered file read-only and check cross-file schema consistency."""
    summary = InspectionSummary()

    for item in discovered_files:
        container = _detect_container(item.path)
        inspection = FileInspection(
            filename=item.filename,
            path=item.path,
            file_format=item.file_format,
            detected_container=container,
            encoding=None,
            delimiter=None,
            source_month=item.source_month,
            table_suffix=item.table_suffix,
        )
        try:
            # Guard against misnamed binary Excel files carrying a .csv extension or vice versa.
            if item.file_format == "CSV" and container in {"XLSX_ZIP", "XLS_OLE"}:
                inspection.error = (
                    f"File extension is .csv but binary signature indicates {container}. "
                    "Clarification required before loading."
                )
            elif item.file_format == "EXCEL" and container == "CSV_TEXT":
                inspection.error = (
                    "File extension is Excel but content appears to be plain-text CSV. "
                    "Clarification required before loading."
                )
            elif item.file_format == "CSV":
                _inspect_csv(item, inspection)
            else:
                _inspect_excel(item, inspection)
        except Exception as exc:
            inspection.error = f"{type(exc).__name__}: {exc}"

        if inspection.worksheet_ambiguous:
            summary.ambiguous_files.append(item.filename)
        if inspection.error:
            summary.failed_inspections.append(item.filename)
            logger.error(
                "Inspection failed | file=%s | error=%s",
                item.filename,
                inspection.error,
            )
        else:
            if not summary.reference_columns:
                summary.reference_columns = list(inspection.columns)
            elif inspection.columns != summary.reference_columns:
                summary.schema_consistent = False
                summary.schema_mismatches.append(item.filename)
                logger.warning(
                    "Schema mismatch detected | file=%s | expected_cols=%d | actual_cols=%d",
                    item.filename,
                    len(summary.reference_columns),
                    inspection.column_count,
                )

            logger.info(
                "Inspection OK | file=%s | format=%s | container=%s | encoding=%s | "
                "worksheet=%s | columns=%d | tx_rows=%d | empty_rows_excluded=%d | "
                "ragged_rows=%d | exact_dup_rows=%d",
                inspection.filename,
                inspection.file_format,
                inspection.detected_container,
                inspection.encoding or "N/A",
                inspection.selected_worksheet,
                inspection.column_count,
                inspection.transaction_row_count,
                inspection.empty_rows_excluded,
                inspection.ragged_row_count,
                inspection.exact_duplicate_row_count,
            )

        summary.inspections.append(inspection)

    return summary
