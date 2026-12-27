import csv
from copy import deepcopy

from harvestiq.duplicate_audit import (
    audit_duplicates,
    export_duplicate_reports,
)


def sample_records():
    return [
        {
            "SOURCE_FILE": "jan.csv",
            "SOURCE_RECORD_NUMBER": 1,
            "TXN_NO": "TX001",
            "PARTY_NAME": "Ramesh Patil",
            "QTY": "10",
            "UNIT": "Qtl",
            "AMOUNT": "35000",
        },
        {
            "SOURCE_FILE": "feb.csv",
            "SOURCE_RECORD_NUMBER": 5,
            "TXN_NO": "TX001",
            "PARTY_NAME": "Ramesh Patil",
            "QTY": "10",
            "UNIT": "Qtl",
            "AMOUNT": "35000",
        },
        {
            "SOURCE_FILE": "jan.csv",
            "SOURCE_RECORD_NUMBER": 12,
            "TXN_NO": "TX002",
            "PARTY_NAME": "TEST",
            "QTY": "1",
            "UNIT": "Qtl",
            "AMOUNT": "50000",
        },
        {
            "SOURCE_FILE": "jan.csv",
            "SOURCE_RECORD_NUMBER": 20,
            "TXN_NO": "TX002",
            "PARTY_NAME": "Shankar Shinde",
            "QTY": "30",
            "UNIT": "Qtl",
            "AMOUNT": "50000",
        },
    ]


def test_audit_identifies_exact_duplicate_groups():
    result = audit_duplicates(sample_records())

    assert len(result["exact_duplicate_groups"]) == 1
    assert len(result["exact_duplicate_rows"]) == 2
    assert result["exact_duplicate_groups"][0]["EXTRA_DUPLICATE_ROWS"] == 1


def test_audit_identifies_transaction_conflicts():
    result = audit_duplicates(sample_records())

    assert len(result["transaction_conflict_groups"]) == 1
    assert len(result["transaction_conflict_rows"]) == 2

    conflict = result["transaction_conflict_groups"][0]

    assert conflict["TXN_NO"] == "TX002"
    assert "PARTY_NAME" in conflict["DIFFERING_COLUMNS"]
    assert "QTY" in conflict["DIFFERING_COLUMNS"]


def test_audit_flags_suspected_test_records():
    result = audit_duplicates(sample_records())

    assert len(result["suspected_test_records"]) == 1
    assert result["suspected_test_records"][0]["PARTY_NAME"] == "TEST"


def test_audit_does_not_modify_source_records():
    records = sample_records()
    original = deepcopy(records)

    audit_duplicates(records)

    assert records == original


def test_export_duplicate_reports(tmp_path):
    result = audit_duplicates(sample_records())

    exported = export_duplicate_reports(result, str(tmp_path))

    assert len(exported) == 3

    with open(
        exported["exact_duplicates"],
        newline="",
        encoding="utf-8",
    ) as file:
        exact_rows = list(csv.DictReader(file))

    with open(
        exported["transaction_conflicts"],
        newline="",
        encoding="utf-8",
    ) as file:
        conflict_rows = list(csv.DictReader(file))

    with open(
        exported["suspected_test_records"],
        newline="",
        encoding="utf-8",
    ) as file:
        test_rows = list(csv.DictReader(file))

    assert len(exact_rows) == 2
    assert len(conflict_rows) == 2
    assert len(test_rows) == 1


def test_empty_input_returns_empty_reports(tmp_path):
    result = audit_duplicates([])

    exported = export_duplicate_reports(result, str(tmp_path))

    assert len(exported) == 3

    for path in exported.values():
        with open(path, newline="", encoding="utf-8") as file:
            assert list(csv.DictReader(file)) == []


def test_blank_transaction_numbers_are_not_grouped():
    records = sample_records()[:2]

    records[0]["TXN_NO"] = ""
    records[1]["TXN_NO"] = ""

    result = audit_duplicates(records)

    assert result["transaction_conflict_groups"] == []


def test_multiple_records_in_one_transaction_conflict():
    records = sample_records()[2:]

    third = deepcopy(records[1])
    third.update({
        "SOURCE_RECORD_NUMBER": 21,
        "PARTY_NAME": "Another Trader",
        "QTY": "20",
    })

    records.append(third)

    result = audit_duplicates(records)

    assert len(result["transaction_conflict_groups"]) == 1
    assert result["transaction_conflict_groups"][0]["RECORD_COUNT"] == 3
    assert len(result["transaction_conflict_rows"]) == 3


def test_test_demo_detection_is_case_insensitive():
    records = sample_records()

    records[2]["PARTY_NAME"] = "dEmO entry"

    result = audit_duplicates(records)

    assert len(result["suspected_test_records"]) == 1
    assert result["suspected_test_records"][0]["PARTY_NAME"] == "dEmO entry"


def test_audit_group_ids_are_repeatable():
    records = sample_records()

    first_result = audit_duplicates(records)
    second_result = audit_duplicates(records)

    first_exact_ids = [
        group["GROUP_ID"]
        for group in first_result["exact_duplicate_groups"]
    ]
    second_exact_ids = [
        group["GROUP_ID"]
        for group in second_result["exact_duplicate_groups"]
    ]

    first_conflict_ids = [
        group["GROUP_ID"]
        for group in first_result["transaction_conflict_groups"]
    ]
    second_conflict_ids = [
        group["GROUP_ID"]
        for group in second_result["transaction_conflict_groups"]
    ]

    assert first_exact_ids == second_exact_ids
    assert first_conflict_ids == second_conflict_ids


def test_empty_transaction_conflict_report_has_all_columns(tmp_path):
    result = audit_duplicates(sample_records()[:2])

    exported = export_duplicate_reports(result, str(tmp_path))

    with open(
        exported["transaction_conflicts"],
        newline="",
        encoding="utf-8",
    ) as file:
        reader = csv.DictReader(file)
        assert len(reader.fieldnames) == 21
        assert "TXN_DATE" in reader.fieldnames
        assert "HAMALI" in reader.fieldnames
        assert list(reader) == []
