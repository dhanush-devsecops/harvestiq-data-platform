"""Phase 3a: Pandas-based raw loading of CSV and Excel monthly files into DuckDB.

Preserves original column names, duplicate records, formatting quirks, and every
business value exactly as received.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone

import duckdb
import pandas as pd

from scripts.checksums import FileChecksum
from scripts.config import (
    META_COLUMNS,
    STATUS_FAILED,
    STATUS_LOADED,
    STATUS_RELOADED,
)
from scripts.database import (
    load_dataframe_atomic,
    record_audit_entry,
    table_name_for_month,
)
from scripts.source_inspection import FileInspection


@dataclass
class FileLoadResult:
    """Outcome of attempting to load one monthly source file into DuckDB."""

    source_filename: str
    file_format: str
    source_month: str | None
    worksheet_name: str | None
    db_table_name: str
    sha256: str
    column_count: int
    original_columns: list[str]
    pandas_row_count: int | None
    db_loaded_row_count: int | None
    empty_rows_dropped: int
    loading_status: str  # LOADED, RELOADED_UNCHANGED, or FAILED
    load_timestamp_utc: str
    remarks: str
    error_message: str | None = None


def _read_source_with_pandas(inspection: FileInspection) -> tuple[pd.DataFrame, int, list[int]]:
    """Read raw source file via Pandas as exact strings without cleaning or coercion.

    Returns (dataframe, empty_rows_dropped, source_row_numbers).
    """
    if inspection.file_format == "CSV":
        df = pd.read_csv(
            inspection.path,
            dtype=str,
            keep_default_na=False,
            na_filter=False,
            encoding=inspection.encoding or "utf-8-sig",
            sep=inspection.delimiter or ",",
            engine="python" if (inspection.delimiter and len(inspection.delimiter) > 1) else "c",
        )
    elif inspection.file_format == "EXCEL":
        if not inspection.selected_worksheet:
            raise ValueError(f"No worksheet selected for Excel file {inspection.filename}")
        df = pd.read_excel(
            inspection.path,
            sheet_name=inspection.selected_worksheet,
            engine="openpyxl",
            dtype=str,
            keep_default_na=False,
            header=inspection.header_row_number - 1,
        )
        # Trim trailing completely empty unnamed columns produced by Excel formatting extents.
        drop_unnamed = [
            col for col in df.columns
            if str(col).startswith("Unnamed:") and df[col].astype(str).str.strip().eq("").all()
        ]
        if drop_unnamed:
            df = df.drop(columns=drop_unnamed)
    else:
        raise ValueError(f"Unsupported file format: {inspection.file_format}")

    # Convert column labels to strings without changing their text.
    df.columns = [str(c) for c in df.columns]

    # Guard against accidental collision with traceability metadata columns.
    collisions = set(df.columns).intersection(META_COLUMNS)
    if collisions:
        raise ValueError(
            f"Original column names collide with reserved metadata columns: {sorted(collisions)}"
        )

    # Track 1-based row numbers matching the original file (header row + 1..N).
    start_row_num = inspection.header_row_number + 1
    df_row_nums = pd.Series(range(start_row_num, start_row_num + len(df)), index=df.index)

    # Exclude ONLY completely empty rows (all columns empty or whitespace-only).
    # Partial rows and duplicate transactions are always retained verbatim.
    is_completely_empty = df.apply(lambda col: col.astype(str).str.strip().eq("")).all(axis=1)
    empty_dropped = int(is_completely_empty.sum())
    if empty_dropped > 0:
        df = df.loc[~is_completely_empty].copy()
        df_row_nums = df_row_nums.loc[~is_completely_empty]

    df = df.reset_index(drop=True)
    source_row_numbers = df_row_nums.reset_index(drop=True).astype(int).tolist()
    return df, empty_dropped, source_row_numbers


def load_all_monthly_files(
    conn: duckdb.DuckDBPyConnection,
    inspections: list[FileInspection],
    checksums_by_file: dict[str, FileChecksum],
    run_id: str,
    logger: logging.Logger,
) -> list[FileLoadResult]:
    """Load each inspected monthly transaction file into its own DuckDB table."""
    results: list[FileLoadResult] = []

    for inspection in inspections:
        load_ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        checksum_rec = checksums_by_file.get(inspection.filename)
        sha256 = checksum_rec.sha256 if checksum_rec else ""
        table_name = table_name_for_month(inspection.table_suffix, inspection.path.stem)

        if inspection.error:
            err_msg = f"Skipped due to inspection error: {inspection.error}"
            logger.error("Load aborted for file=%s | %s", inspection.filename, err_msg)
            record_audit_entry(
                conn,
                run_id=run_id,
                load_timestamp_utc=load_ts,
                source_filename=inspection.filename,
                source_month=inspection.source_month,
                worksheet_name=inspection.selected_worksheet,
                db_table_name=table_name,
                file_format=inspection.file_format,
                sha256=sha256,
                original_row_count=None,
                loaded_row_count=None,
                action=STATUS_FAILED,
                loading_status=STATUS_FAILED,
                remarks=err_msg,
            )
            results.append(
                FileLoadResult(
                    source_filename=inspection.filename,
                    file_format=inspection.file_format,
                    source_month=inspection.source_month,
                    worksheet_name=inspection.selected_worksheet,
                    db_table_name=table_name,
                    sha256=sha256,
                    column_count=inspection.column_count,
                    original_columns=list(inspection.columns),
                    pandas_row_count=None,
                    db_loaded_row_count=None,
                    empty_rows_dropped=0,
                    loading_status=STATUS_FAILED,
                    load_timestamp_utc=load_ts,
                    remarks=err_msg,
                    error_message=err_msg,
                )
            )
            continue

        try:
            df, empty_dropped, source_row_numbers = _read_source_with_pandas(inspection)
            original_columns = list(df.columns)

            # Cross-check header names and row count against independent inspection.
            if original_columns != inspection.columns:
                raise ValueError(
                    f"Header mismatch between inspection ({len(inspection.columns)} cols) "
                    f"and Pandas reader ({len(original_columns)} cols)."
                )
            if len(df) != inspection.transaction_row_count:
                raise ValueError(
                    f"Parsed row count mismatch vs inspection: "
                    f"pandas={len(df)}, inspection={inspection.transaction_row_count}."
                )

            # Attach traceability metadata WITHOUT altering any original column or value.
            df["_source_filename"] = inspection.filename
            df["_source_worksheet"] = inspection.selected_worksheet or ""
            df["_source_month"] = inspection.source_month or ""
            df["_source_row_number"] = source_row_numbers
            df["_source_sha256"] = sha256
            df["_load_timestamp_utc"] = load_ts

            action, db_count = load_dataframe_atomic(
                conn=conn,
                table_name=table_name,
                df=df,
                original_columns=original_columns,
                expected_sha256=sha256,
                expected_row_count=len(df),
                logger=logger,
            )

            remark = (
                f"Loaded verbatim as VARCHAR into {table_name} "
                f"(idempotent replace; no duplicates created)"
                if action == STATUS_RELOADED
                else f"Loaded verbatim as VARCHAR into {table_name}"
            )
            if inspection.file_format == "CSV":
                remark += "; source is CSV (no worksheet)"
            if inspection.exact_duplicate_row_count > 0:
                remark += f"; {inspection.exact_duplicate_row_count} exact duplicate row(s) preserved"

            record_audit_entry(
                conn,
                run_id=run_id,
                load_timestamp_utc=load_ts,
                source_filename=inspection.filename,
                source_month=inspection.source_month,
                worksheet_name=inspection.selected_worksheet,
                db_table_name=table_name,
                file_format=inspection.file_format,
                sha256=sha256,
                original_row_count=inspection.transaction_row_count,
                loaded_row_count=db_count,
                action=action,
                loading_status=action,
                remarks=remark,
            )

            results.append(
                FileLoadResult(
                    source_filename=inspection.filename,
                    file_format=inspection.file_format,
                    source_month=inspection.source_month,
                    worksheet_name=inspection.selected_worksheet,
                    db_table_name=table_name,
                    sha256=sha256,
                    column_count=len(original_columns),
                    original_columns=original_columns,
                    pandas_row_count=len(df),
                    db_loaded_row_count=db_count,
                    empty_rows_dropped=empty_dropped,
                    loading_status=action,
                    load_timestamp_utc=load_ts,
                    remarks=remark,
                )
            )
        except Exception as exc:
            err_msg = f"{type(exc).__name__}: {exc}"
            logger.error("Load failed | file=%s | table=%s | error=%s", inspection.filename, table_name, err_msg)
            record_audit_entry(
                conn,
                run_id=run_id,
                load_timestamp_utc=load_ts,
                source_filename=inspection.filename,
                source_month=inspection.source_month,
                worksheet_name=inspection.selected_worksheet,
                db_table_name=table_name,
                file_format=inspection.file_format,
                sha256=sha256,
                original_row_count=inspection.transaction_row_count,
                loaded_row_count=None,
                action=STATUS_FAILED,
                loading_status=STATUS_FAILED,
                remarks=err_msg,
            )
            results.append(
                FileLoadResult(
                    source_filename=inspection.filename,
                    file_format=inspection.file_format,
                    source_month=inspection.source_month,
                    worksheet_name=inspection.selected_worksheet,
                    db_table_name=table_name,
                    sha256=sha256,
                    column_count=inspection.column_count,
                    original_columns=list(inspection.columns),
                    pandas_row_count=None,
                    db_loaded_row_count=None,
                    empty_rows_dropped=0,
                    loading_status=STATUS_FAILED,
                    load_timestamp_utc=load_ts,
                    remarks=err_msg,
                    error_message=err_msg,
                )
            )

    return results
