"""Phase 3b: DuckDB database management, atomic monthly loads, and query helpers."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import duckdb
import pandas as pd

from scripts.config import (
    AUDIT_TABLE_NAME,
    COMBINED_VIEW_NAME,
    MONTHLY_TABLE_PREFIX,
    STATUS_LOADED,
    STATUS_RELOADED,
)

SAFE_SUFFIX_RE = re.compile(r"^\d{4}_\d{2}$")


def quote_ident(identifier: str) -> str:
    """Safely double-quote a DuckDB SQL identifier."""
    return '"' + identifier.replace('"', '""') + '"'


def table_name_for_month(table_suffix: str | None, fallback_stem: str) -> str:
    """Build deterministic DuckDB table name for one monthly source file."""
    if table_suffix and SAFE_SUFFIX_RE.fullmatch(table_suffix):
        return f"{MONTHLY_TABLE_PREFIX}{table_suffix}"
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", fallback_stem).strip("_").lower()
    return f"{MONTHLY_TABLE_PREFIX}{cleaned}"


def connect_duckdb(db_path: Path) -> duckdb.DuckDBPyConnection:
    """Open (or create) the local DuckDB database under data/working/."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(db_path))


def ensure_audit_table(conn: duckdb.DuckDBPyConnection) -> None:
    """Create the load audit log table if it does not already exist."""
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {quote_ident(AUDIT_TABLE_NAME)} (
            run_id VARCHAR,
            load_timestamp_utc VARCHAR,
            source_filename VARCHAR,
            source_month VARCHAR,
            worksheet_name VARCHAR,
            db_table_name VARCHAR,
            file_format VARCHAR,
            sha256 VARCHAR,
            original_row_count BIGINT,
            loaded_row_count BIGINT,
            action VARCHAR,
            loading_status VARCHAR,
            remarks VARCHAR
        )
        """
    )


def _fetch_one(
    conn: duckdb.DuckDBPyConnection,
    sql: str,
    params: list | None = None,
) -> tuple | None:
    """Execute a query and fully drain the result (required in DuckDB 2.0+)."""
    rows = conn.execute(sql, params or []).fetchall()
    return rows[0] if rows else None


def table_exists(conn: duckdb.DuckDBPyConnection, table_name: str) -> bool:
    """Check whether a base table exists in the DuckDB main schema."""
    row = _fetch_one(
        conn,
        """
        SELECT COUNT(*)
        FROM information_schema.tables
        WHERE table_schema = 'main'
          AND table_type = 'BASE TABLE'
          AND table_name = ?
        """,
        [table_name],
    )
    return bool(row and row[0] > 0)


def query_table_row_count(conn: duckdb.DuckDBPyConnection, table_name: str) -> int:
    """Return exact row count stored inside a DuckDB table."""
    if not table_exists(conn, table_name):
        raise LookupError(f"DuckDB table does not exist: {table_name}")
    row = _fetch_one(conn, f"SELECT COUNT(*) FROM {quote_ident(table_name)}")
    return int(row[0]) if row else 0


def query_table_columns(conn: duckdb.DuckDBPyConnection, table_name: str) -> list[str]:
    """Return ordered column names from an existing DuckDB table."""
    rows = conn.execute(f"DESCRIBE {quote_ident(table_name)}").fetchall()
    return [str(r[0]) for r in rows]


def _existing_table_matches_checksum(
    conn: duckdb.DuckDBPyConnection,
    table_name: str,
    expected_sha256: str,
    expected_row_count: int,
) -> bool:
    """Check if an already-loaded monthly table has the exact same SHA-256 and count."""
    if not table_exists(conn, table_name):
        return False
    cols = query_table_columns(conn, table_name)
    if "_source_sha256" not in cols:
        return False
    row = _fetch_one(
        conn,
        f"""
        SELECT COUNT(*), COUNT(DISTINCT _source_sha256), MIN(_source_sha256)
        FROM {quote_ident(table_name)}
        """,
    )
    if not row:
        return False
    existing_count, distinct_hashes, only_hash = row
    return (
        int(existing_count) == expected_row_count
        and int(distinct_hashes) == (1 if expected_row_count > 0 else 0)
        and (expected_row_count == 0 or only_hash == expected_sha256)
    )


def load_dataframe_atomic(
    conn: duckdb.DuckDBPyConnection,
    table_name: str,
    df: pd.DataFrame,
    original_columns: list[str],
    expected_sha256: str,
    expected_row_count: int,
    logger: logging.Logger,
) -> tuple[str, int]:
    """Atomically load a monthly DataFrame into its dedicated DuckDB table.

    All original columns are stored as VARCHAR to preserve raw values exactly
    as received (no float rounding, date coercion, or null substitution).
    Rerunning replaces the target table via a staged swap inside a transaction,
    guaranteeing zero duplicate rows.
    """
    already_identical = _existing_table_matches_checksum(
        conn, table_name, expected_sha256, expected_row_count
    )

    stage_view = "_tmp_pd_stage"
    stage_table = f"_stg_{table_name}"
    select_expressions: list[str] = []
    for col in df.columns:
        qcol = quote_ident(col)
        if col == "_source_row_number":
            select_expressions.append(f"CAST({qcol} AS BIGINT) AS {qcol}")
        else:
            select_expressions.append(f"CAST({qcol} AS VARCHAR) AS {qcol}")
    select_sql = ", ".join(select_expressions)

    conn.register(stage_view, df)
    try:
        conn.execute("BEGIN TRANSACTION")
        try:
            conn.execute(
                f"CREATE OR REPLACE TABLE {quote_ident(stage_table)} AS "
                f"SELECT {select_sql} FROM {quote_ident(stage_view)}"
            )
            staged_row = _fetch_one(
                conn, f"SELECT COUNT(*) FROM {quote_ident(stage_table)}"
            )
            staged_count = int(staged_row[0]) if staged_row else 0
            if staged_count != expected_row_count:
                raise RuntimeError(
                    f"Staged row count mismatch for {table_name}: "
                    f"expected={expected_row_count}, staged={staged_count}"
                )

            # Verify every original column survived unchanged in exact order.
            staged_cols = query_table_columns(conn, stage_table)
            if staged_cols[: len(original_columns)] != original_columns:
                raise RuntimeError(
                    f"Original column header preservation failed for {table_name}."
                )

            conn.execute(
                f"CREATE OR REPLACE TABLE {quote_ident(table_name)} AS "
                f"SELECT * FROM {quote_ident(stage_table)}"
            )
            conn.execute(f"DROP TABLE IF EXISTS {quote_ident(stage_table)}")
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            try:
                conn.execute(f"DROP TABLE IF EXISTS {quote_ident(stage_table)}")
            except Exception:
                pass
            raise
    finally:
        conn.unregister(stage_view)

    action = STATUS_RELOADED if already_identical else STATUS_LOADED
    final_count = query_table_row_count(conn, table_name)
    logger.info(
        "DuckDB load committed | table=%s | action=%s | rows=%d | columns=%d",
        table_name,
        action,
        final_count,
        len(df.columns),
    )
    return action, final_count


def record_audit_entry(
    conn: duckdb.DuckDBPyConnection,
    *,
    run_id: str,
    load_timestamp_utc: str,
    source_filename: str,
    source_month: str | None,
    worksheet_name: str | None,
    db_table_name: str,
    file_format: str,
    sha256: str,
    original_row_count: int | None,
    loaded_row_count: int | None,
    action: str,
    loading_status: str,
    remarks: str,
) -> None:
    """Append one audit record to _load_audit_log without deleting prior history."""
    conn.execute(
        f"""
        INSERT INTO {quote_ident(AUDIT_TABLE_NAME)} (
            run_id, load_timestamp_utc, source_filename, source_month, worksheet_name,
            db_table_name, file_format, sha256, original_row_count, loaded_row_count,
            action, loading_status, remarks
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            run_id,
            load_timestamp_utc,
            source_filename,
            source_month or "",
            worksheet_name or "",
            db_table_name,
            file_format,
            sha256,
            original_row_count,
            loaded_row_count,
            action,
            loading_status,
            remarks,
        ],
    )


def rebuild_combined_view(
    conn: duckdb.DuckDBPyConnection,
    monthly_tables: list[str],
    logger: logging.Logger,
) -> tuple[bool, int | None]:
    """Create/refresh a non-duplicating SQL VIEW uniting all monthly tables.

    Data remains physically stored in separate monthly tables; this view only
    provides convenient read access across all months when schemas match.
    """
    if not monthly_tables:
        return False, None

    ref_cols = query_table_columns(conn, monthly_tables[0])
    for tbl in monthly_tables[1:]:
        if query_table_columns(conn, tbl) != ref_cols:
            logger.warning(
                "Skipped combined view %s because schema differs on table %s",
                COMBINED_VIEW_NAME,
                tbl,
            )
            return False, None

    col_list = ", ".join(quote_ident(c) for c in ref_cols)
    union_sql = " UNION ALL ".join(
        f"SELECT {col_list} FROM {quote_ident(tbl)}" for tbl in sorted(monthly_tables)
    )
    conn.execute(
        f"CREATE OR REPLACE VIEW {quote_ident(COMBINED_VIEW_NAME)} AS {union_sql}"
    )
    view_row = _fetch_one(
        conn, f"SELECT COUNT(*) FROM {quote_ident(COMBINED_VIEW_NAME)}"
    )
    view_count = int(view_row[0]) if view_row else 0
    logger.info(
        "Combined view refreshed | view=%s | tables=%d | total_rows=%d",
        COMBINED_VIEW_NAME,
        len(monthly_tables),
        view_count,
    )
    return True, view_count


def list_monthly_tables(conn: duckdb.DuckDBPyConnection) -> list[str]:
    """List all monthly transaction base tables currently in DuckDB."""
    rows = conn.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'main'
          AND table_type = 'BASE TABLE'
          AND table_name LIKE ?
        ORDER BY table_name
        """,
        [f"{MONTHLY_TABLE_PREFIX}%"],
    ).fetchall()
    return [str(r[0]) for r in rows]
