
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
            "PARTY_NAME": "SYNTHETIC_PARTY_A",
            "MOBILE": "SYNTHETIC_PHONE_A",
            "VILLAGE": "SYNTHETIC_VILLAGE_A",
            "PARTY_CODE": "SYNTHETIC_CODE_A",
            "QTY": "10",
            "UNIT": "Qtl",
            "AMOUNT": "35000",
        },
        {
            "SOURCE_FILE": "feb.csv",
            "SOURCE_RECORD_NUMBER": 5,
            "TXN_NO": "TX001",
            "PARTY_NAME": "SYNTHETIC_PARTY_A",
            "MOBILE": "SYNTHETIC_PHONE_A",
            "VILLAGE": "SYNTHETIC_VILLAGE_A",
            "PARTY_CODE": "SYNTHETIC_CODE_A",
            "QTY": "10",
            "UNIT": "Qtl",
            "AMOUNT": "35000",
        },
        {
            "SOURCE_FILE": "jan.csv",
            "SOURCE_RECORD_NUMBER": 12,
            "TXN_NO": "TX002",
            "PARTY_NAME": "TEST",
            "MOBILE": "",
            "VILLAGE": "",
            "PARTY_CODE": "",
            "QTY": "1",
            "UNIT": "Qtl",
            "AMOUNT": "50000",
        },
        {
            "SOURCE_FILE": "jan.csv",
            "SOURCE_RECORD_NUMBER": 20,
            "TXN_NO": "TX002",
            "PARTY_NAME": "SYNTHETIC_PARTY_B",
            "MOBILE": "SYNTHETIC_PHONE_B",
            "VILLAGE": "SYNTHETIC_VILLAGE_B",
            "PARTY_CODE": "SYNTHETIC_CODE_B",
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
    assert "QTY" in conflict["DIFFERING_COLUMNS"]
    assert "PARTY_NAME" not in conflict["DIFFERING_COLUMNS"]


def test_audit_flags_suspected_test_records_without_name():
    result = audit_duplicates(sample_records())

    assert len(result["suspected_test_records"]) == 1

    flagged = result["suspected_test_records"][0]

    assert flagged["TXN_NO"] == "TX002"
    assert flagged["FLAG"] == "SUSPECTED_TEST_OR_DEMO"
    assert "PARTY_NAME" not in flagged
    assert "MOBILE" not in flagged
    assert "VILLAGE" not in flagged
    assert "PARTY_CODE" not in flagged

def test_audit_does_not_modify_source_records():
    records = sample_records()
    original = deepcopy(records)

    audit_duplicates(records)

    assert records == original


def test_export_duplicate_reports(tmp_path):
    result = audit_duplicates(sample_records())

    exported = export_duplicate_reports(result, str(tmp_path))

    assert len(exported) == 3

    all_report_text = ""

    for path in exported.values():
        with open(path, encoding="utf-8") as file:
            all_report_text += file.read()

    with open(exported["exact_duplicates"], newline="", encoding="utf-8") as file:
        exact_rows = list(csv.DictReader(file))

    with open(exported["transaction_conflicts"], newline="", encoding="utf-8") as file:
        conflict_reader = csv.DictReader(file)
        conflict_rows = list(conflict_reader)
        conflict_columns = conflict_reader.fieldnames

    with open(exported["suspected_test_records"], newline="", encoding="utf-8") as file:
        test_reader = csv.DictReader(file)
        test_rows = list(test_reader)
        test_columns = test_reader.fieldnames

    assert len(exact_rows) == 2
    assert len(conflict_rows) == 2
    assert len(test_rows) == 1

    sensitive_fields = {"PARTY_NAME", "MOBILE", "VILLAGE", "PARTY_CODE"}

    assert sensitive_fields.isdisjoint(conflict_columns)
    assert sensitive_fields.isdisjoint(test_columns)

    assert "SYNTHETIC_PARTY_A" not in all_report_text
    assert "SYNTHETIC_PARTY_B" not in all_report_text
    assert "SYNTHETIC_PHONE_A" not in all_report_text
    assert "SYNTHETIC_PHONE_B" not in all_report_text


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
    assert result["suspected_test_records"][0]["FLAG"] == "SUSPECTED_TEST_OR_DEMO"
    assert "PARTY_NAME" not in result["suspected_test_records"][0]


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


def test_empty_transaction_conflict_report_has_safe_columns(tmp_path):
    result = audit_duplicates(sample_records()[:2])

    exported = export_duplicate_reports(result, str(tmp_path))

    with open(exported["transaction_conflicts"], newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        assert reader.fieldnames == [
            "GROUP_ID",
            "TXN_NO",
            "SOURCE_FILE",
            "SOURCE_RECORD_NUMBER",
        ]
        assert list(reader) == []
