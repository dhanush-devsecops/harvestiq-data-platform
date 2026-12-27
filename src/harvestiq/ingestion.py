import csv
import io
import zipfile
from pathlib import Path


EXPECTED_SOURCE_COLUMNS = [
    "TXN_NO",
    "TXN_DATE",
    "TYPE",
    "PARTY_CODE",
    "PARTY_NAME",
    "MOBILE",
    "VILLAGE",
    "VARIETY",
    "GRADE",
    "QTY",
    "UNIT",
    "RATE",
    "AMOUNT",
    "MARKET",
    "PAY_DATE",
    "REMARKS",
    "COMMISSION",
    "HAMALI",
]


def load_raw_transactions(archive_path: str) -> list[dict]:
    archive = Path(archive_path)

    if not archive.is_file():
        raise FileNotFoundError(f"Archive not found: {archive}")

    transactions = []

    with zipfile.ZipFile(archive) as z:
        csv_files = sorted(
            name for name in z.namelist()
            if name.lower().endswith(".csv")
        )

        if not csv_files:
            raise ValueError("No CSV files found in archive")

        for filename in csv_files:
            with z.open(filename) as raw:
                with io.TextIOWrapper(
                    raw,
                    encoding="utf-8-sig",
                    newline="",
                ) as text:
                    reader = csv.DictReader(text)

                    if reader.fieldnames != EXPECTED_SOURCE_COLUMNS:
                        raise ValueError(
                            f"Unexpected schema in {filename}"
                        )

                    for record_number, row in enumerate(reader, start=1):
                        if None in row or any(
                            value is None for value in row.values()
                        ):
                            raise ValueError(
                                f"Malformed record in {filename}, "
                                f"record {record_number}"
                            )

                        transaction = dict(row)

                        transaction["SOURCE_FILE"] = Path(
                            filename
                        ).name

                        transaction["SOURCE_RECORD_NUMBER"] = (
                            record_number
                        )

                        transactions.append(transaction)

    return transactions
