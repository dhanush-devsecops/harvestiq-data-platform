from copy import deepcopy

from harvestiq.validation import (
    parse_decimal,
    validate_transaction,
)


def valid_record():
    return {
        "TXN_DATE": "10-12-2025",
        "PAY_DATE": "11-12-2025",
        "TYPE": "Aavak",
        "QTY": "10",
        "UNIT": "Qtl",
        "RATE": "3500",
        "AMOUNT": "35000",
    }


def test_parse_decimal():
    assert parse_decimal("1,250.50") == 1250.50
    assert parse_decimal("0") == 0
    assert parse_decimal("") is None
    assert parse_decimal("invalid") is None


def test_valid_transaction_has_no_issues():
    assert validate_transaction(valid_record()) == []


def test_missing_payment_date_is_warning():
    record = valid_record()
    record["PAY_DATE"] = ""

    issues = validate_transaction(record)

    assert any(
        issue["code"] == "MISSING_PAYMENT_DATE"
        and issue["severity"] == "WARNING"
        for issue in issues
    )


def test_invalid_numeric_values_are_errors():
    record = valid_record()
    record["QTY"] = "abc"
    record["RATE"] = "0"
    record["AMOUNT"] = "-100"

    issues = validate_transaction(record)
    codes = {issue["code"] for issue in issues}

    assert "INVALID_QTY" in codes
    assert "NON_POSITIVE_RATE" in codes
    assert "NON_POSITIVE_AMOUNT" in codes


def test_unknown_type_and_unit_are_flagged():
    record = valid_record()
    record["TYPE"] = "Unknown"
    record["UNIT"] = "Unknown"

    issues = validate_transaction(record)
    codes = {issue["code"] for issue in issues}

    assert "UNKNOWN_TRANSACTION_TYPE" in codes
    assert "UNKNOWN_UNIT" in codes


def test_invalid_dates_are_flagged():
    record = valid_record()
    record["TXN_DATE"] = "2026-02-30"
    record["PAY_DATE"] = "2026-02-30"

    issues = validate_transaction(record)
    codes = {issue["code"] for issue in issues}

    assert "INVALID_TRANSACTION_DATE" in codes
    assert "INVALID_PAYMENT_DATE" in codes


def test_earlier_payment_date_is_warning():
    record = valid_record()
    record["PAY_DATE"] = "09-12-2025"

    issues = validate_transaction(record)

    assert any(
        issue["code"] == "PAYMENT_BEFORE_TRANSACTION"
        and issue["severity"] == "WARNING"
        for issue in issues
    )


def test_validation_does_not_modify_source_record():
    record = valid_record()
    original = deepcopy(record)

    validate_transaction(record)

    assert record == original
