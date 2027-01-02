"""Phase 1a: Source file discovery inside data/raw/ (strictly read-only)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from scripts.config import (
    CSV_EXTENSIONS,
    EXCEL_EXTENSIONS,
    EXPECTED_MONTHLY_FILE_COUNT,
    MONTH_PATTERN,
    SUPPORTED_EXTENSIONS,
)


@dataclass(frozen=True)
class DiscoveredFile:
    """Metadata for a single candidate source file found in data/raw/."""

    path: Path
    filename: str
    extension: str
    file_format: str  # "CSV" or "EXCEL"
    file_size_bytes: int
    source_month: str | None  # e.g. "2025-12"
    table_suffix: str | None  # e.g. "2025_12"


@dataclass
class DiscoveryResult:
    """Summary of everything discovered inside data/raw/."""

    raw_dir: Path
    source_files: list[DiscoveredFile] = field(default_factory=list)
    unexpected_files: list[str] = field(default_factory=list)
    ignored_lock_files: list[str] = field(default_factory=list)
    duplicate_months: dict[str, list[str]] = field(default_factory=dict)
    missing_month_labels: list[str] = field(default_factory=list)
    format_counts: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_exact_expected_count(self) -> bool:
        return len(self.source_files) == EXPECTED_MONTHLY_FILE_COUNT

    @property
    def has_ambiguities(self) -> bool:
        return bool(
            self.unexpected_files
            or self.duplicate_months
            or self.missing_month_labels
        )


def _extract_month(filename: str) -> tuple[str | None, str | None]:
    """Extract YYYY-MM and YYYY_MM from a filename stem if present."""
    stem = Path(filename).stem
    matches = MONTH_PATTERN.findall(stem)
    if len(matches) != 1:
        return None, None
    year, month = matches[0]
    return f"{year}-{month}", f"{year}_{month}"


def discover_source_files(raw_dir: Path, logger: logging.Logger) -> DiscoveryResult:
    """Discover monthly transaction files in raw_dir without modifying anything."""
    if not raw_dir.exists():
        raise FileNotFoundError(f"Source directory does not exist: {raw_dir}")
    if not raw_dir.is_dir():
        raise NotADirectoryError(f"Source path is not a directory: {raw_dir}")

    result = DiscoveryResult(raw_dir=raw_dir)
    month_to_files: dict[str, list[str]] = {}

    for entry in sorted(raw_dir.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_file():
            result.unexpected_files.append(f"{entry.name} (non-file entry)")
            continue

        # Ignore temporary Office lock files without deleting or touching them.
        if entry.name.startswith("~$"):
            result.ignored_lock_files.append(entry.name)
            continue

        ext = entry.suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            result.unexpected_files.append(entry.name)
            continue

        if ext in EXCEL_EXTENSIONS:
            file_format = "EXCEL"
        elif ext in CSV_EXTENSIONS:
            file_format = "CSV"
        else:
            result.unexpected_files.append(entry.name)
            continue

        source_month, table_suffix = _extract_month(entry.name)
        discovered = DiscoveredFile(
            path=entry,
            filename=entry.name,
            extension=ext,
            file_format=file_format,
            file_size_bytes=entry.stat().st_size,
            source_month=source_month,
            table_suffix=table_suffix,
        )
        result.source_files.append(discovered)
        result.format_counts[file_format] = result.format_counts.get(file_format, 0) + 1

        if source_month is None:
            result.missing_month_labels.append(entry.name)
        else:
            month_to_files.setdefault(source_month, []).append(entry.name)

    for month, filenames in sorted(month_to_files.items()):
        if len(filenames) > 1:
            result.duplicate_months[month] = filenames

    # Record clear structural findings / format discrepancies as warnings.
    if not result.is_exact_expected_count:
        result.warnings.append(
            f"Expected {EXPECTED_MONTHLY_FILE_COUNT} monthly files, found {len(result.source_files)}."
        )
    if result.format_counts.get("CSV", 0) > 0 and result.format_counts.get("EXCEL", 0) == 0:
        result.warnings.append(
            f"Format discrepancy: all {result.format_counts['CSV']} discovered files are CSV (.csv), "
            "not Excel (.xlsx/.xls)."
        )
    elif result.format_counts.get("CSV", 0) > 0 and result.format_counts.get("EXCEL", 0) > 0:
        result.warnings.append(
            f"Mixed source formats detected: {result.format_counts}."
        )
    if result.unexpected_files:
        result.warnings.append(
            f"Unexpected non-supported entries found in raw directory: {result.unexpected_files}"
        )
    if result.duplicate_months:
        result.warnings.append(
            f"Duplicate monthly files detected for same YYYY-MM: {result.duplicate_months}"
        )
    if result.missing_month_labels:
        result.warnings.append(
            f"Could not unambiguously infer YYYY-MM month label from filenames: {result.missing_month_labels}"
        )

    logger.info(
        "File discovery completed | raw_dir=%s | supported_files=%d | format_counts=%s | "
        "unexpected=%d | duplicate_months=%d | missing_month_labels=%d",
        raw_dir,
        len(result.source_files),
        result.format_counts,
        len(result.unexpected_files),
        len(result.duplicate_months),
        len(result.missing_month_labels),
    )
    for warning in result.warnings:
        logger.warning("Discovery note: %s", warning)

    return result
