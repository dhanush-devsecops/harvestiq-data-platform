
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path


CANONICAL_UNIT = "Qtl"
KILOGRAMS_PER_QUINTAL = Decimal("100")


STANDARDIZED_COLUMNS = [
    "SOURCE_FILE",
    "SOURCE_RECORD_NUMBER",
    "TYPE",
    "VARIETY",
    "GRADE",
    "QTY",
    "UNIT",
    "STANDARD_QTY_QTL",
    "STANDARD_UNIT",
    "UNIT_CONVERSION_STATUS",
]


def parse_quantity(value) -> Decimal | None:
    """Parse a finite source quantity without modifying its original value."""

    if value is None:
        return None

    text = str(value).strip()

    if not text:
        return None

    try:
        parsed = Decimal(text.replace(",", ""))

        if not parsed.is_finite():
            return None

        return parsed

    except InvalidOperation:
        return None


def standardize_record(record: dict) -> dict:
    """
    Return a copy of a transaction with standardised quantity fields.

    Original QTY and UNIT values are preserved.
    """

    result = dict(record)

    quantity = parse_quantity(record.get("QTY"))
    unit = (record.get("UNIT") or "").strip()

    result["STANDARD_QTY_QTL"] = None
    result["STANDARD_UNIT"] = None

    if quantity is None or quantity <= 0:
        result["UNIT_CONVERSION_STATUS"] = "INVALID_QUANTITY"
        return result

    if unit == "Qtl":
        result["STANDARD_QTY_QTL"] = quantity
        result["STANDARD_UNIT"] = CANONICAL_UNIT
        result["UNIT_CONVERSION_STATUS"] = "CONVERTED"

    elif unit == "Kg":
        result["STANDARD_QTY_QTL"] = (
            quantity / KILOGRAMS_PER_QUINTAL
        )
        result["STANDARD_UNIT"] = CANONICAL_UNIT
        result["UNIT_CONVERSION_STATUS"] = "CONVERTED"

    elif unit == "Box":
        result["UNIT_CONVERSION_STATUS"] = (
            "PENDING_PACKAGE_MAPPING"
        )

    else:
        result["UNIT_CONVERSION_STATUS"] = "UNKNOWN_UNIT"

    return result


def standardize_records(records: list[dict]) -> list[dict]:
    """Standardise quantities while preserving original records."""

    return [
        standardize_record(record)
        for record in records
    ]


def export_standardized_records(
    records: list[dict],
    output_path: str,
) -> str:
    """Export quantity-standardised data using privacy-safe columns."""

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=STANDARDIZED_COLUMNS,
            extrasaction="ignore",
        )

        writer.writeheader()
        writer.writerows(records)

    return str(path)
