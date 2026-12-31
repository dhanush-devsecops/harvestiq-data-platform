from collections import Counter
from pathlib import Path

from harvestiq.units import (
    standardize_records,
    export_standardized_records,
)
from harvestiq.profiling import profile_archive, save_profile
from harvestiq.ingestion import load_raw_transactions
from harvestiq.duplicate_audit import (
    audit_duplicates,
    export_duplicate_reports,
)
from harvestiq.quality import assess_records, export_quality_reports


DEFAULT_ARCHIVE = Path(
    "data/raw/PGA_gul_patti_Dec25_Nov26.zip"
)

DEFAULT_OUTPUT_DIR = Path("data/interim")


def run_pipeline(
    archive_path: str = str(DEFAULT_ARCHIVE),
    output_dir: str = str(DEFAULT_OUTPUT_DIR),
) -> dict:
    archive = Path(archive_path)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    print("\n===== HARVESTIQ DATA PIPELINE =====")

    # 1. Profile source archive
    print("\n[1/6] Profiling source archive...")

    profile = profile_archive(str(archive))

    if profile["total_files"] == 0:
        raise ValueError("No CSV files found in source archive.")

    save_profile(
        profile,
        str(output / "source_profile.json"),
    )

    print(f"Files inspected: {profile['total_files']}")
    print(f"Rows discovered: {profile['total_rows']}")

    invalid_rows = sum(
        file["invalid_column_rows"]
        for file in profile["files"]
    )

    if invalid_rows:
        raise ValueError(
            f"Profiling found {invalid_rows} rows "
            "with an incorrect number of columns. "
            "Pipeline stopped."
        )

    # 2. Load source records
    print("\n[2/6] Loading raw transactions...")

    records = load_raw_transactions(str(archive))

    print(f"Records loaded: {len(records)}")

    if len(records) != profile["total_rows"]:
        raise ValueError(
            "Profile and ingestion row counts do not match. "
            "Pipeline stopped."
        )

    # 3. Standardise transaction quantities
    print("\n[3/6] Standardising quantities...")

    standardized_records = standardize_records(records)

    standardized_path = export_standardized_records(
        standardized_records,
        str(output / "standardized_quantities.csv"),
    )

    converted_count = sum(
        row["UNIT_CONVERSION_STATUS"] == "CONVERTED"
        for row in standardized_records
    )

    pending_count = sum(
        row["UNIT_CONVERSION_STATUS"] == "PENDING_PACKAGE_MAPPING"
        for row in standardized_records
    )

    print(f"Records standardised: {len(standardized_records)}")
    print(f"Converted records: {converted_count}")
    print(f"Pending Box mapping: {pending_count}")

    # 4. Audit duplicates and transaction conflicts
    print("\n[4/6] Auditing duplicates and conflicts...")

    duplicate_audit = audit_duplicates(records)

    duplicate_report_paths = export_duplicate_reports(
        duplicate_audit,
        str(output),
    )

    print(
        "Exact duplicate groups: "
        f"{len(duplicate_audit['exact_duplicate_groups'])}"
    )

    print(
        "Extra duplicate rows: "
        f"{sum(g['EXTRA_DUPLICATE_ROWS'] for g in duplicate_audit['exact_duplicate_groups'])}"
    )

    print(
        "Transaction conflict groups: "
        f"{len(duplicate_audit['transaction_conflict_groups'])}"
    )

    print(
        "Suspected TEST/DEMO records: "
        f"{len(duplicate_audit['suspected_test_records'])}"
    )

    # 5. Assess data quality
    print("\n[5/6] Assessing data quality...")

    quality = assess_records(records)

    statuses = Counter(
        result["STATUS"]
        for result in quality["record_results"]
    )

    print(f"Total records: {quality['total_records']}")
    print(f"PASS: {statuses.get('PASS', 0)}")
    print(f"WARNING: {statuses.get('WARNING', 0)}")
    print(f"ERROR: {statuses.get('ERROR', 0)}")
    print(f"Total issues: {len(quality['issue_results'])}")

    # 6. Export quality reports
    print("\n[6/6] Exporting quality reports...")

    quality_report_paths = export_quality_reports(
        quality,
        str(output),
    )

    report_paths = {
        "source_profile": str(output / "source_profile.json"),
        "standardized_quantities": standardized_path,
        **duplicate_report_paths,
        **quality_report_paths,
    }

    for report_name, path in report_paths.items():
        print(f"{report_name}: {path}")

    print("\n===== PIPELINE COMPLETED =====")

    return {
        "profile": profile,
        "total_records": len(records),
        "duplicate_audit": duplicate_audit,
        "quality": quality,
        "report_paths": report_paths,
    }


def main():
    run_pipeline()


if __name__ == "__main__":
    main()
