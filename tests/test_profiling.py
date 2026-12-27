import csv
import zipfile

import pytest

from harvestiq.profiling import profile_archive


HEADERS = [f"COL_{i}" for i in range(1, 19)]


def create_archive(path, header, rows):
    with zipfile.ZipFile(path, "w") as archive:
        with archive.open("sample.csv", "w") as raw:
            import io

            text = io.TextIOWrapper(
                raw, encoding="utf-8", newline=""
            )
            writer = csv.writer(text)
            writer.writerow(header)
            writer.writerows(rows)
            text.flush()


def test_profile_valid_archive(tmp_path):
    archive = tmp_path / "valid.zip"

    row = ["value"] * 18
    row[2] = ""

    create_archive(archive, HEADERS, [row, row])

    result = profile_archive(str(archive))

    assert result["total_files"] == 1
    assert result["total_rows"] == 2
    assert result["files"][0]["column_count"] == 18
    assert result["files"][0]["invalid_column_rows"] == 0
    assert result["files"][0]["blank_counts"]["COL_3"] == 2


def test_reject_unexpected_header_count(tmp_path):
    archive = tmp_path / "wrong_columns.zip"

    create_archive(archive, HEADERS[:-1], [])

    with pytest.raises(ValueError, match="expected 18 columns"):
        profile_archive(str(archive))


def test_reject_duplicate_headers(tmp_path):
    archive = tmp_path / "duplicate_headers.zip"

    duplicate_headers = HEADERS.copy()
    duplicate_headers[-1] = duplicate_headers[0]

    create_archive(archive, duplicate_headers, [])

    with pytest.raises(ValueError, match="Duplicate column names"):
        profile_archive(str(archive))


def test_detect_invalid_row_column_count(tmp_path):
    archive = tmp_path / "invalid_row.zip"

    invalid_row = ["value"] * 17

    create_archive(archive, HEADERS, [invalid_row])

    result = profile_archive(str(archive))

    assert result["total_rows"] == 1
    assert result["files"][0]["invalid_column_rows"] == 1
