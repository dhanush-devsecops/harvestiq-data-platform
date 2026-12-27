import csv
import io
import zipfile

import pytest

from harvestiq.ingestion import (
    EXPECTED_SOURCE_COLUMNS,
    load_raw_transactions,
)


def create_archive(path, headers, rows):
    with zipfile.ZipFile(path, "w") as archive:
        with archive.open("sample.csv", "w") as raw:
            text = io.TextIOWrapper(
                raw, encoding="utf-8", newline=""
            )
            writer = csv.writer(text)
            writer.writerow(headers)
            writer.writerows(rows)
            text.flush()


def test_load_valid_records_with_traceability(tmp_path):
    archive = tmp_path / "valid.zip"

    first_row = ["A"] * 18
    second_row = ["B"] * 18

    create_archive(
        archive,
        EXPECTED_SOURCE_COLUMNS,
        [first_row, second_row],
    )

    records = load_raw_transactions(str(archive))

    assert len(records) == 2
    assert records[0]["SOURCE_FILE"] == "sample.csv"
    assert records[0]["SOURCE_RECORD_NUMBER"] == 1
    assert records[1]["SOURCE_RECORD_NUMBER"] == 2
    assert records[0]["TXN_NO"] == "A"
    assert records[0]["AMOUNT"] == "A"


def test_reject_unexpected_schema(tmp_path):
    archive = tmp_path / "wrong_schema.zip"

    create_archive(
        archive,
        EXPECTED_SOURCE_COLUMNS[:-1],
        [],
    )

    with pytest.raises(ValueError, match="Unexpected schema"):
        load_raw_transactions(str(archive))


def test_reject_malformed_record(tmp_path):
    archive = tmp_path / "malformed.zip"

    create_archive(
        archive,
        EXPECTED_SOURCE_COLUMNS,
        [["A"] * 17],
    )

    with pytest.raises(ValueError, match="Malformed record"):
        load_raw_transactions(str(archive))


def test_reject_missing_archive(tmp_path):
    archive = tmp_path / "missing.zip"

    with pytest.raises(FileNotFoundError):
        load_raw_transactions(str(archive))
