"""Phase 2: SHA-256 checksum calculation, persistence, and integrity verification."""

from __future__ import annotations

import csv
import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from scripts.file_discovery import DiscoveredFile

CHUNK_SIZE = 65536  # 64 KiB streaming reads

CHECKSUM_FIELDNAMES = (
    "source_filename",
    "file_format",
    "file_size_bytes",
    "sha256",
    "source_last_modified_utc",
    "checksum_timestamp_utc",
)


@dataclass(frozen=True)
class FileChecksum:
    """Integrity record for a single original source file."""

    source_filename: str
    file_format: str
    file_size_bytes: int
    sha256: str
    source_last_modified_utc: str
    checksum_timestamp_utc: str


def compute_sha256(file_path: Path) -> str:
    """Compute hex-encoded SHA-256 digest of file_path using streaming reads."""
    digest = hashlib.sha256()
    with file_path.open("rb") as fh:
        while True:
            chunk = fh.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def compute_checksums(
    discovered_files: list[DiscoveredFile],
    logger: logging.Logger,
) -> list[FileChecksum]:
    """Compute SHA-256 checksums for all discovered source files without modifying them."""
    now_utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
    records: list[FileChecksum] = []

    for item in discovered_files:
        stat = item.path.stat()
        last_mod_utc = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(timespec="seconds")
        sha256 = compute_sha256(item.path)
        record = FileChecksum(
            source_filename=item.filename,
            file_format=item.file_format,
            file_size_bytes=stat.st_size,
            sha256=sha256,
            source_last_modified_utc=last_mod_utc,
            checksum_timestamp_utc=now_utc,
        )
        records.append(record)
        logger.info(
            "Checksum computed | file=%s | size_bytes=%d | sha256=%s",
            record.source_filename,
            record.file_size_bytes,
            record.sha256,
        )

    return records


def save_checksums_csv(records: list[FileChecksum], output_path: Path, logger: logging.Logger) -> None:
    """Write checksum records to checksums/source_file_checksums.csv."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CHECKSUM_FIELDNAMES)
        writer.writeheader()
        for rec in records:
            writer.writerow(
                {
                    "source_filename": rec.source_filename,
                    "file_format": rec.file_format,
                    "file_size_bytes": rec.file_size_bytes,
                    "sha256": rec.sha256,
                    "source_last_modified_utc": rec.source_last_modified_utc,
                    "checksum_timestamp_utc": rec.checksum_timestamp_utc,
                }
            )
    logger.info("Checksums saved | path=%s | file_count=%d", output_path, len(records))


def load_checksums_csv(checksum_path: Path) -> dict[str, FileChecksum]:
    """Load previously saved SHA-256 baseline records keyed by source_filename."""
    records: dict[str, FileChecksum] = {}
    with checksum_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            records[row["source_filename"]] = FileChecksum(
                source_filename=row["source_filename"],
                file_format=row["file_format"],
                file_size_bytes=int(row["file_size_bytes"]),
                sha256=row["sha256"],
                source_last_modified_utc=row["source_last_modified_utc"],
                checksum_timestamp_utc=row["checksum_timestamp_utc"],
            )
    return records


def verify_source_integrity(
    baseline_records: list[FileChecksum],
    raw_dir: Path,
    logger: logging.Logger,
) -> tuple[bool, list[str]]:
    """Verify every original source file still exists with identical size and SHA-256."""
    issues: list[str] = []
    for rec in baseline_records:
        file_path = raw_dir / rec.source_filename
        if not file_path.exists():
            issues.append(f"MISSING source file: {rec.source_filename}")
            continue
        current_size = file_path.stat().st_size
        current_sha = compute_sha256(file_path)
        if current_size != rec.file_size_bytes:
            issues.append(
                f"SIZE CHANGED for {rec.source_filename}: "
                f"baseline={rec.file_size_bytes}, current={current_size}"
            )
        if current_sha != rec.sha256:
            issues.append(
                f"SHA-256 CHANGED for {rec.source_filename}: "
                f"baseline={rec.sha256}, current={current_sha}"
            )

    if issues:
        for issue in issues:
            logger.error("Source integrity failure | %s", issue)
        return False, issues

    logger.info("Source integrity verified | all %d original files unchanged", len(baseline_records))
    return True, []
