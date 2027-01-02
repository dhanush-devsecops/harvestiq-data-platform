"""Configuration, project paths, and logging setup for HarvestIQ Week 2 Task 1."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
import re

# Project root resolved dynamically relative to this file (HarvestIQ(week2)/).
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Standard directory layout.
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
WORKING_DIR = DATA_DIR / "working"
LOGS_DIR = PROJECT_ROOT / "logs"
REPORTS_DIR = PROJECT_ROOT / "reports"
CHECKSUMS_DIR = PROJECT_ROOT / "checksums"

# Output artifacts.
DUCKDB_PATH = WORKING_DIR / "harvestiq_transactions.duckdb"
CHECKSUMS_CSV = CHECKSUMS_DIR / "source_file_checksums.csv"
RECONCILIATION_CSV = REPORTS_DIR / "Task1_Load_Reconciliation.csv"
RECONCILIATION_XLSX = REPORTS_DIR / "Task1_Load_Reconciliation.xlsx"
SUMMARY_TXT = REPORTS_DIR / "Task1_Summary.txt"
LOADING_LOG = LOGS_DIR / "loading.log"
ERRORS_LOG = LOGS_DIR / "errors.log"

# Pipeline expectations and format rules.
EXPECTED_MONTHLY_FILE_COUNT = 12
EXCEL_EXTENSIONS = frozenset({".xlsx", ".xlsm", ".xls"})
CSV_EXTENSIONS = frozenset({".csv"})
SUPPORTED_EXTENSIONS = EXCEL_EXTENSIONS | CSV_EXTENSIONS
CSV_WORKSHEET_LABEL = "N/A (CSV)"
DEFAULT_CSV_ENCODINGS = ("utf-8-sig", "utf-8", "cp1252")

# DuckDB table naming.
MONTHLY_TABLE_PREFIX = "raw_transactions_"
AUDIT_TABLE_NAME = "_load_audit_log"
COMBINED_VIEW_NAME = "v_all_monthly_transactions"

# Traceability metadata columns appended without modifying original columns.
META_COLUMNS = (
    "_source_filename",
    "_source_worksheet",
    "_source_month",
    "_source_row_number",
    "_source_sha256",
    "_load_timestamp_utc",
)

# Regex matching YYYY_MM or YYYY-MM inside a monthly filename stem.
MONTH_PATTERN = re.compile(r"(?<!\d)(20\d{2})[_-](0[1-9]|1[0-2])(?!\d)")

# Month-name patterns for inspecting date strings (structural diagnostics only).
DATE_FORMAT_PATTERNS = (
    ("YYYY-MM-DD", re.compile(r"^\d{4}-\d{2}-\d{2}$")),
    ("DD-MM-YYYY", re.compile(r"^\d{2}-\d{2}-\d{4}$")),
    ("DD/MM/YY", re.compile(r"^\d{2}/\d{2}/\d{2}$")),
    ("D-Mon-YY", re.compile(r"^\d{1,2}-[A-Za-z]{3}-\d{2}$")),
)

# Keywords used only to rank candidate transaction worksheets in Excel files.
SUMMARY_SHEET_KEYWORDS = ("summary", "readme", "notes", "info", "instructions", "index", "toc", "lookup", "master", "ref")
TRANSACTION_SHEET_KEYWORDS = ("txn", "trans", "transaction", "data", "ledger", "patti", "aavak", "sale", "purchase", "detail")

# Status constants.
STATUS_LOADED = "LOADED"
STATUS_RELOADED = "RELOADED_UNCHANGED"
STATUS_FAILED = "FAILED"
STATUS_SKIPPED = "SKIPPED"
RECON_MATCH = "MATCH"
RECON_MISMATCH = "MISMATCH"
RECON_ERROR = "ERROR"


@dataclass(frozen=True)
class PipelinePaths:
    """Resolved runtime paths allowing isolated testing overrides."""

    raw_dir: Path = RAW_DIR
    working_dir: Path = WORKING_DIR
    logs_dir: Path = LOGS_DIR
    reports_dir: Path = REPORTS_DIR
    checksums_dir: Path = CHECKSUMS_DIR
    db_path: Path = DUCKDB_PATH
    checksums_csv: Path = CHECKSUMS_CSV
    reconciliation_csv: Path = RECONCILIATION_CSV
    reconciliation_xlsx: Path = RECONCILIATION_XLSX
    summary_txt: Path = SUMMARY_TXT
    loading_log: Path = LOADING_LOG
    errors_log: Path = ERRORS_LOG


def ensure_output_dirs(paths: PipelinePaths) -> None:
    """Ensure writable output directories exist (never alters data/raw/)."""
    for directory in (
        paths.working_dir,
        paths.logs_dir,
        paths.reports_dir,
        paths.checksums_dir,
    ):
        directory.mkdir(parents=True, exist_ok=True)


def setup_logging(paths: PipelinePaths) -> logging.Logger:
    """Configure dedicated file loggers for loading.log and errors.log.

    No personal or sensitive transaction values should ever be passed to loggers.
    """
    ensure_output_dirs(paths)
    logger = logging.getLogger("harvestiq.task1")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    # Clear prior handlers so repeated calls inside the same process don't duplicate lines.
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )

    # General audit log (appends across runs so rerun verification is preserved).
    loading_handler = logging.FileHandler(paths.loading_log, mode="a", encoding="utf-8", delay=False)
    loading_handler.setLevel(logging.INFO)
    loading_handler.setFormatter(formatter)
    logger.addHandler(loading_handler)

    # Dedicated error log (WARNING+ so warnings/errors are isolated; created even if 0 errors).
    error_handler = logging.FileHandler(paths.errors_log, mode="a", encoding="utf-8", delay=False)
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)

    return logger
