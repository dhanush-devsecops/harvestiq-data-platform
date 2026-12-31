import csv
import pytest

from harvestiq import pipeline


def sample_record():
    return {
        "SOURCE_FILE": "sample.csv",
        "SOURCE_RECORD_NUMBER": 1,
        "TXN_NO": "TX001",
        "TXN_DATE": "10-12-2025",
        "PAY_DATE": "11-12-2025",
        "TYPE": "Aavak",
        "QTY": "10",
        "UNIT": "Qtl",
        "RATE": "3500",
        "AMOUNT": "35000",
        "PARTY_NAME": "Ramesh Patil",
    }


def sample_profile(total_rows=1, invalid_rows=0):
    return {
        "archive": "sample.zip",
        "total_files": 1,
        "total_rows": total_rows,
        "files": [
            {
                "filename": "sample.csv",
                "rows": total_rows,
                "column_count": 18,
                "invalid_column_rows": invalid_rows,
            }
        ],
    }


def test_pipeline_completes_successfully(monkeypatch, tmp_path):
    monkeypatch.setattr(
        pipeline,
        "profile_archive",
        lambda path: sample_profile(),
    )

    monkeypatch.setattr(
        pipeline,
        "load_raw_transactions",
        lambda path: [sample_record()],
    )

    result = pipeline.run_pipeline(
        archive_path="sample.zip",
        output_dir=str(tmp_path),
    )

    assert result["total_records"] == 1
    assert result["quality"]["total_records"] == 1

    audit = result["duplicate_audit"]

    assert audit["total_records"] == 1
    assert audit["exact_duplicate_groups"] == []
    assert audit["transaction_conflict_groups"] == []
    assert audit["suspected_test_records"] == []

    expected_reports = [
        "source_profile.json",
        "standardized_quantities.csv",
        "exact_duplicates.csv",
        "transaction_conflicts.csv",
        "suspected_test_records.csv",
        "record_quality_report.csv",
        "quality_issues_report.csv",
    ]

    for filename in expected_reports:
        assert (tmp_path / filename).exists()

    assert len(result["report_paths"]) == 7

def test_pipeline_duplicate_audit_exports_findings(
    monkeypatch, tmp_path
):
    first = sample_record()
    second = sample_record().copy()

    second.update({
        "SOURCE_RECORD_NUMBER": 2,
        "PARTY_NAME": "TEST",
        "QTY": "1",
    })

    records = [first, second]

    monkeypatch.setattr(
        pipeline,
        "profile_archive",
        lambda path: sample_profile(total_rows=2),
    )

    monkeypatch.setattr(
        pipeline,
        "load_raw_transactions",
        lambda path: records,
    )

    result = pipeline.run_pipeline(
        archive_path="sample.zip",
        output_dir=str(tmp_path),
    )

    audit = result["duplicate_audit"]

    assert len(audit["transaction_conflict_groups"]) == 1
    assert len(audit["transaction_conflict_rows"]) == 2
    assert len(audit["suspected_test_records"]) == 1

    with open(
        tmp_path / "transaction_conflicts.csv",
        newline="",
        encoding="utf-8",
    ) as file:
        conflicts = list(csv.DictReader(file))

    assert len(conflicts) == 2


def test_pipeline_stops_on_invalid_row_structure(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        pipeline,
        "profile_archive",
        lambda path: sample_profile(invalid_rows=1),
    )

    def unexpected_load(path):
        pytest.fail("Ingestion should not run after profiling failure")

    monkeypatch.setattr(
        pipeline,
        "load_raw_transactions",
        unexpected_load,
    )

    with pytest.raises(ValueError, match="incorrect number of columns"):
        pipeline.run_pipeline(
            archive_path="sample.zip",
            output_dir=str(tmp_path),
        )


def test_pipeline_stops_on_row_count_mismatch(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        pipeline,
        "profile_archive",
        lambda path: sample_profile(total_rows=2),
    )

    monkeypatch.setattr(
        pipeline,
        "load_raw_transactions",
        lambda path: [sample_record()],
    )

    with pytest.raises(ValueError, match="row counts do not match"):
        pipeline.run_pipeline(
            archive_path="sample.zip",
            output_dir=str(tmp_path),
        )
