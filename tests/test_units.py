
from decimal import Decimal

from harvestiq.units import standardize_record, standardize_records


def test_quintal_remains_unchanged():
    record = {"QTY": "5", "UNIT": "Qtl"}

    result = standardize_record(record)

    assert result["STANDARD_QTY_QTL"] == Decimal("5")
    assert result["STANDARD_UNIT"] == "Qtl"
    assert result["UNIT_CONVERSION_STATUS"] == "CONVERTED"


def test_kg_converts_to_quintal():
    record = {"QTY": "250", "UNIT": "Kg"}

    result = standardize_record(record)

    assert result["STANDARD_QTY_QTL"] == Decimal("2.5")
    assert result["STANDARD_UNIT"] == "Qtl"


def test_box_remains_pending():
    record = {"QTY": "10", "UNIT": "Box"}

    result = standardize_record(record)

    assert result["STANDARD_QTY_QTL"] is None
    assert result["STANDARD_UNIT"] is None
    assert result["UNIT_CONVERSION_STATUS"] == "PENDING_PACKAGE_MAPPING"


def test_unknown_unit_is_not_converted():
    record = {"QTY": "10", "UNIT": "Unknown"}

    result = standardize_record(record)

    assert result["STANDARD_QTY_QTL"] is None
    assert result["UNIT_CONVERSION_STATUS"] == "UNKNOWN_UNIT"


def test_invalid_quantity_is_flagged():
    record = {"QTY": "abc", "UNIT": "Kg"}

    result = standardize_record(record)

    assert result["STANDARD_QTY_QTL"] is None
    assert result["UNIT_CONVERSION_STATUS"] == "INVALID_QUANTITY"


def test_original_values_are_preserved():
    record = {"QTY": "250", "UNIT": "Kg"}

    result = standardize_record(record)

    assert result["QTY"] == "250"
    assert result["UNIT"] == "Kg"


def test_multiple_records_are_standardized():
    records = [
        {"QTY": "100", "UNIT": "Kg"},
        {"QTY": "3", "UNIT": "Qtl"},
    ]

    results = standardize_records(records)

    assert len(results) == 2
    assert results[0]["STANDARD_QTY_QTL"] == Decimal("1")
    assert results[1]["STANDARD_QTY_QTL"] == Decimal("3")


import csv

from harvestiq.units import export_standardized_records


def test_export_standardized_records_excludes_personal_data(tmp_path):
    records = standardize_records([
        {
            "SOURCE_FILE": "sample.csv",
            "SOURCE_RECORD_NUMBER": 1,
            "TYPE": "Aavak",
            "VARIETY": "Gul",
            "GRADE": "A",
            "QTY": "250",
            "UNIT": "Kg",
            "PARTY_NAME": "Fictional Farmer",
            "MOBILE": "9999999999",
            "STANDARD_QTY_QTL": Decimal("2.5"),
            "STANDARD_UNIT": "Qtl",
            "UNIT_CONVERSION_STATUS": "CONVERTED",
        }
    ])

    output_path = tmp_path / "standardized_quantities.csv"

    export_standardized_records(records, str(output_path))

    with output_path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["STANDARD_QTY_QTL"] == "2.5"
    assert rows[0]["STANDARD_UNIT"] == "Qtl"
    assert "PARTY_NAME" not in rows[0]
    assert "MOBILE" not in rows[0]
    assert "Fictional Farmer" not in output_path.read_text()
    assert "9999999999" not in output_path.read_text()

def test_nan_quantity_is_flagged():
    record = {
        "QTY": "NaN",
        "UNIT": "Kg",
    }

    result = standardize_record(record)

    assert result["UNIT_CONVERSION_STATUS"] == "INVALID_QUANTITY"
    assert result["STANDARD_QTY_QTL"] is None


def test_infinity_quantity_is_flagged():
    record = {
        "QTY": "Infinity",
        "UNIT": "Kg",
    }

    result = standardize_record(record)

    assert result["UNIT_CONVERSION_STATUS"] == "INVALID_QUANTITY"
    assert result["STANDARD_QTY_QTL"] is None
