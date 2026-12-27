import csv
import re
from collections import defaultdict
from pathlib import Path


METADATA_FIELDS = {
    "SOURCE_FILE",
    "SOURCE_RECORD_NUMBER",
}

TEST_DEMO_PATTERN = re.compile(
    r"\b(?:TEST|DEMO)\b",
    re.IGNORECASE,
)


def audit_duplicates(records: list[dict]) -> dict:
    if not records:
        return {
            "total_records": 0,
            "exact_duplicate_groups": [],
            "exact_duplicate_rows": [],
            "transaction_conflict_groups": [],
            "transaction_conflict_rows": [],
            "suspected_test_records": [],
        }

    source_columns = [
        column
        for column in records[0]
        if column not in METADATA_FIELDS
    ]

    expected_columns = set(source_columns)

    for record in records:
        actual_columns = set(record) - METADATA_FIELDS

        if actual_columns != expected_columns:
            raise ValueError(
                "Records do not have a consistent source schema."
            )

    # 1. Group exact duplicate source rows.
    signatures = defaultdict(list)

    for record in records:
        signature = tuple(
            record.get(column)
            for column in source_columns
        )
        signatures[signature].append(record)

    exact_duplicate_groups = []
    exact_duplicate_rows = []

    for group_number, (signature, group) in enumerate(
        signatures.items(),
        start=1,
    ):
        if len(group) < 2:
            continue

        group_id = f"EXACT-{group_number:04d}"

        exact_duplicate_groups.append({
            "GROUP_ID": group_id,
            "TXN_NO": group[0].get("TXN_NO"),
            "RECORD_COUNT": len(group),
            "EXTRA_DUPLICATE_ROWS": len(group) - 1,
        })

        for record in group:
            exact_duplicate_rows.append({
                "GROUP_ID": group_id,
                "TXN_NO": record.get("TXN_NO"),
                "SOURCE_FILE": record.get("SOURCE_FILE"),
                "SOURCE_RECORD_NUMBER": record.get(
                    "SOURCE_RECORD_NUMBER"
                ),
                "RECORD_COUNT": len(group),
            })

    # 2. Group repeated transaction numbers.
    transactions = defaultdict(list)

    for record in records:
        txn_no = record.get("TXN_NO")

        if txn_no is not None and str(txn_no).strip():
            transactions[txn_no].append(record)

    transaction_conflict_groups = []
    transaction_conflict_rows = []

    for txn_no, group in transactions.items():
        if len(group) < 2:
            continue

        differing_columns = [
            column
            for column in source_columns
            if len({
                record.get(column)
                for record in group
            }) > 1
        ]

        if not differing_columns:
            continue

        group_id = f"CONFLICT-{len(transaction_conflict_groups) + 1:04d}"

        transaction_conflict_groups.append({
            "GROUP_ID": group_id,
            "TXN_NO": txn_no,
            "RECORD_COUNT": len(group),
            "DIFFERING_COLUMNS": "|".join(differing_columns),
        })

        for record in group:
            row = {
                "GROUP_ID": group_id,
                "TXN_NO": txn_no,
                "SOURCE_FILE": record.get("SOURCE_FILE"),
                "SOURCE_RECORD_NUMBER": record.get(
                    "SOURCE_RECORD_NUMBER"
                ),
            }

            for column in source_columns:
                row[column] = record.get(column)

            transaction_conflict_rows.append(row)

    # 3. Flag suspected TEST/DEMO records.
    suspected_test_records = []

    for record in records:
        party_name = str(record.get("PARTY_NAME") or "")

        if TEST_DEMO_PATTERN.search(party_name):
            suspected_test_records.append({
                "SOURCE_FILE": record.get("SOURCE_FILE"),
                "SOURCE_RECORD_NUMBER": record.get(
                    "SOURCE_RECORD_NUMBER"
                ),
                "TXN_NO": record.get("TXN_NO"),
                "PARTY_NAME": party_name,
                "FLAG": "SUSPECTED_TEST_OR_DEMO",
            })

    return {
        "total_records": len(records),
        "exact_duplicate_groups": exact_duplicate_groups,
        "exact_duplicate_rows": exact_duplicate_rows,
        "transaction_conflict_groups": transaction_conflict_groups,
        "transaction_conflict_rows": transaction_conflict_rows,
        "suspected_test_records": suspected_test_records,
    }


def export_duplicate_reports(result: dict, output_dir: str) -> dict:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    reports = {
        "exact_duplicates": (
            output / "exact_duplicates.csv",
            result["exact_duplicate_rows"],
        ),
        "transaction_conflicts": (
            output / "transaction_conflicts.csv",
            result["transaction_conflict_rows"],
        ),
        "suspected_test_records": (
            output / "suspected_test_records.csv",
            result["suspected_test_records"],
        ),
    }

    exported = {}

    for report_name, (path, rows) in reports.items():
        if rows:
            columns = list(rows[0].keys())
        elif report_name == "exact_duplicates":
            columns = [
                "GROUP_ID",
                "TXN_NO",
                "SOURCE_FILE",
                "SOURCE_RECORD_NUMBER",
                "RECORD_COUNT",
            ]
        elif report_name == "transaction_conflicts":
            columns = [
                "GROUP_ID",
                "TXN_NO",
                "SOURCE_FILE",
                "SOURCE_RECORD_NUMBER",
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
        else:
            columns = [
                "SOURCE_FILE",
                "SOURCE_RECORD_NUMBER",
                "TXN_NO",
                "PARTY_NAME",
                "FLAG",
            ]

        with path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as file:
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

        exported[report_name] = str(path)

    return exported
