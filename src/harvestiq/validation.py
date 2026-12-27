from decimal import Decimal, InvalidOperation

from harvestiq.dates import (
    parse_source_date,
    classify_payment_date,
)


VALID_TYPES = {
    "Aavak",
    "Patti",
    "Purchase",
    "Sale",
    "SALE",
    "Vikri",
}

VALID_UNITS = {"Qtl", "Kg", "Box"}
NUMERIC_FIELDS = ("QTY", "RATE", "AMOUNT")


def parse_decimal(value):
    if value is None or not value.strip():
        return None

    try:
        return Decimal(value.strip().replace(",", ""))
    except InvalidOperation:
        return None


def validate_transaction(record: dict) -> list[dict]:
    issues = []

    def add_issue(code, severity, field):
        issues.append({
            "code": code,
            "severity": severity,
            "field": field,
        })

    if parse_source_date(record.get("TXN_DATE")) is None:
        add_issue("INVALID_TRANSACTION_DATE", "ERROR", "TXN_DATE")

    payment_status = classify_payment_date(
        record.get("TXN_DATE"),
        record.get("PAY_DATE"),
    )

    if payment_status == "MISSING_PAYMENT_DATE":
        add_issue("MISSING_PAYMENT_DATE", "WARNING", "PAY_DATE")
    elif payment_status == "INVALID_PAYMENT_DATE":
        add_issue("INVALID_PAYMENT_DATE", "ERROR", "PAY_DATE")
    elif payment_status == "PAYMENT_BEFORE_TRANSACTION":
        add_issue("PAYMENT_BEFORE_TRANSACTION", "WARNING", "PAY_DATE")

    for field in NUMERIC_FIELDS:
        value = parse_decimal(record.get(field))

        if value is None:
            add_issue(f"INVALID_{field}", "ERROR", field)
        elif value <= 0:
            add_issue(f"NON_POSITIVE_{field}", "ERROR", field)

    transaction_type = (record.get("TYPE") or "").strip()

    if transaction_type not in VALID_TYPES:
        add_issue("UNKNOWN_TRANSACTION_TYPE", "ERROR", "TYPE")

    unit = (record.get("UNIT") or "").strip()

    if unit not in VALID_UNITS:
        add_issue("UNKNOWN_UNIT", "ERROR", "UNIT")

    return issues
