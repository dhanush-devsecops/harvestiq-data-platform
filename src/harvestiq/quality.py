from collections import Counter

from harvestiq.validation import validate_transaction


def assess_records(records: list[dict]) -> dict:
    record_results = []
    issue_results = []

    issue_counts = Counter()
    severity_counts = Counter()

    for record in records:
        issues = validate_transaction(record)

        status = "PASS"

        if any(issue["severity"] == "ERROR" for issue in issues):
            status = "ERROR"
        elif issues:
            status = "WARNING"

        record_results.append({
            "SOURCE_FILE": record["SOURCE_FILE"],
            "SOURCE_RECORD_NUMBER": record["SOURCE_RECORD_NUMBER"],
            "TXN_NO": record.get("TXN_NO"),
            "STATUS": status,
            "ISSUE_COUNT": len(issues),
        })

        for issue in issues:
            result = {
                "SOURCE_FILE": record["SOURCE_FILE"],
                "SOURCE_RECORD_NUMBER": record["SOURCE_RECORD_NUMBER"],
                "TXN_NO": record.get("TXN_NO"),
                "ISSUE_CODE": issue["code"],
                "SEVERITY": issue["severity"],
                "FIELD": issue["field"],
            }

            issue_results.append(result)

            issue_counts[issue["code"]] += 1
            severity_counts[issue["severity"]] += 1

    return {
        "total_records": len(records),
        "record_results": record_results,
        "issue_results": issue_results,
        "issue_counts": dict(issue_counts),
        "severity_counts": dict(severity_counts),
    }


def export_quality_reports(result: dict, output_dir: str) -> dict:
    import csv
    from pathlib import Path

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    reports = {
        "record_report": (
            output / "record_quality_report.csv",
            result["record_results"],
            [
                "SOURCE_FILE",
                "SOURCE_RECORD_NUMBER",
                "TXN_NO",
                "STATUS",
                "ISSUE_COUNT",
            ],
        ),
        "issue_report": (
            output / "quality_issues_report.csv",
            result["issue_results"],
            [
                "SOURCE_FILE",
                "SOURCE_RECORD_NUMBER",
                "TXN_NO",
                "ISSUE_CODE",
                "SEVERITY",
                "FIELD",
            ],
        ),
    }

    exported = {}

    for report_name, (path, rows, columns) in reports.items():
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

        exported[report_name] = str(path)

    return exported
