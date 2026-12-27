import csv
import json
import zipfile
from pathlib import Path


EXPECTED_COLUMNS = 18


def profile_archive(archive_path: str) -> dict:
    archive = Path(archive_path)

    if not archive.exists():
        raise FileNotFoundError(f"Archive not found: {archive}")

    profile = {
        "archive": archive.name,
        "files": [],
        "total_rows": 0,
        "total_files": 0,
    }

    with zipfile.ZipFile(archive) as z:
        csv_files = sorted(
            name for name in z.namelist()
            if name.lower().endswith(".csv")
        )

        for filename in csv_files:
            with z.open(filename) as raw:
                with __import__("io").TextIOWrapper(
                    raw, encoding="utf-8-sig", newline=""
                ) as text:
                    reader = csv.reader(text)

                    header = next(reader, [])

                    if not header:
                        raise ValueError(
                            f"Missing header in {filename}"
                        )

                    if len(header) != EXPECTED_COLUMNS:
                        raise ValueError(
                            f"{filename}: expected "
                            f"{EXPECTED_COLUMNS} columns, "
                            f"found {len(header)}"
                        )

                    if len(set(header)) != len(header):
                        raise ValueError(
                            f"Duplicate column names in {filename}"
                        )

                    blank_counts = {
                        column: 0 for column in header
                    }

                    row_count = 0
                    invalid_column_rows = 0

                    for row in reader:
                        row_count += 1

                        if len(row) != len(header):
                            invalid_column_rows += 1

                        for index, column in enumerate(header):
                            value = (
                                row[index].strip()
                                if index < len(row)
                                else ""
                            )

                            if not value:
                                blank_counts[column] += 1

            file_profile = {
                "filename": Path(filename).name,
                "rows": row_count,
                "column_count": len(header),
                "columns": header,
                "invalid_column_rows": invalid_column_rows,
                "blank_counts": blank_counts,
            }

            profile["files"].append(file_profile)
            profile["total_rows"] += row_count

    profile["total_files"] = len(profile["files"])
    return profile


def save_profile(profile: dict, output_path: str) -> None:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        json.dumps(profile, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    report = profile_archive(
        "data/raw/PGA_gul_patti_Dec25_Nov26.zip"
    )

    save_profile(
        report,
        "data/interim/source_profile.json",
    )

    print("SOURCE DATA PROFILE")
    print("===================")
    print(f"Files inspected: {report['total_files']}")
    print(f"Total rows: {report['total_rows']}")

    for file in report["files"]:
        print(
            f"{file['filename']}: "
            f"{file['rows']} rows | "
            f"{file['column_count']} columns | "
            f"{file['invalid_column_rows']} invalid rows"
        )

    print("\nProfile saved to data/interim/source_profile.json")
