from datetime import date

from harvestiq.dates import (
    parse_source_date,
    classify_payment_date,
)


def test_supported_date_formats():
    assert parse_source_date("2-Apr-26") == date(2026, 4, 2)
    assert parse_source_date("01-12-2025") == date(2025, 12, 1)
    assert parse_source_date("04/12/25") == date(2025, 12, 4)
    assert parse_source_date("2025-12-04") == date(2025, 12, 4)


def test_invalid_calendar_dates():
    assert parse_source_date("29/02/26") is None
    assert parse_source_date("2026-02-30") is None
    assert parse_source_date("29-02-2026") is None
    assert parse_source_date("30-02-2026") is None


def test_blank_date():
    assert parse_source_date("") is None
    assert parse_source_date(None) is None


def test_payment_date_classification():
    assert classify_payment_date(
        "10-12-2025", "09-12-2025"
    ) == "PAYMENT_BEFORE_TRANSACTION"

    assert classify_payment_date(
        "10-12-2025", "10-12-2025"
    ) == "SAME_DAY_PAYMENT"

    assert classify_payment_date(
        "10-12-2025", "11-12-2025"
    ) == "PAYMENT_AFTER_TRANSACTION"

    assert classify_payment_date(
        "10-12-2025", ""
    ) == "MISSING_PAYMENT_DATE"

    assert classify_payment_date(
        "10-12-2025", "2026-02-30"
    ) == "INVALID_PAYMENT_DATE"
