import csv

from harvestiq.quality import (
    assess_records,
    export_quality_reports,
)


def sample_records():
    return [
        {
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
        },
        {
            "SOURCE_FILE": "sample.csv",
            "SOURCE_RECORD_NUMBER": 2,
            "TXN_NO": "TX002",
            "TXN_DATE": "10-12-2025",
            "PAY_DATE": "",
            "TYPE": "Purchase",
            "QTY": "5",
            "UNIT": "Kg",
            "RATE": "100",
            "AMOUNT": "500",
        },
    ]


def test_assess_records_accounts_for_every_record():
    result = assess_records(sample_records())

    assert result["total_records"] == 2
    assert len(result["record_results"]) == 2


def test_assess_records_classifies_status():
    result = assess_records(sample_records())

    statuses = [row["STATUS"] for row in result["record_results"]]

    assert statuses == ["PASS", "WARNING"]


def test_issue_results_keep_source_references():
    result = assess_records(sample_records())

    issue = result["issue_results"][0]

    assert issue["SOURCE_FILE"] == "sample.csv"
    assert issue["SOURCE_RECORD_NUMBER"] == 2
    assert issue["TXN_NO"] == "TX002"
    assert issue["ISSUE_CODE"] == "MISSING_PAYMENT_DATE"


def test_export_quality_reports(tmp_path):
    result = assess_records(sample_records())

    exported = export_quality_reports(result, str(tmp_path))

    with open(exported["record_report"], newline="", encoding="utf-8") as file:
        records = list(csv.DictReader(file))

    with open(exported["issue_report"], newline="", encoding="utf-8") as file:
        issues = list(csv.DictReader(file))

    assert len(records) == 2
    assert len(issues) == 1

    assert records[0]["STATUS"] == "PASS"
    assert records[1]["STATUS"] == "WARNING"

    assert issues[0]["ISSUE_CODE"] == "MISSING_PAYMENT_DATE"
