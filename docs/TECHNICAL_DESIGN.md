# HarvestIQ
## Technical Design Document (TDD)

**Project:** HarvestIQ – Phase 1: Data Foundation and Market Analytics  
**Client:** Panchganga Gul Adat, Kolhapur, Maharashtra  
**Document Version:** 0.1 – Initial Draft  
**Prepared:** 26 December 2026  
**Status:** Draft – Team Review and Client Approval Pending

---

## 1. Executive Summary

HarvestIQ is a data foundation and market analytics platform proposed for Panchganga Gul Adat, a jaggery commission agency in Kolhapur, Maharashtra.

The platform will organize the client's auction, sales, payment and public market-price records into a reliable analytical system.

The project addresses three primary business questions:

1. Are auction prices fair compared with the same-day Kolhapur market price for the same colour grade?
2. How much money remains blocked when farmers are paid before traders settle their payments, and what is the associated interest cost?
3. Which jaggery packs and grades generate better business performance?

The first release focuses on data ingestion, validation, structured analytical storage, business measures, dashboards and reporting. Forecasting is outside Phase 1 and is reserved for Release 2.0.

## 2. Project Scope

### 2.1 In Scope

- Process all twelve monthly source files as received.
- Inspect and document source structures and fields.
- Account for every source row.
- Validate data quality on every processing run.
- Identify duplicates and test records.
- Build structured analytical tables.
- Integrate relevant public market-price data.
- Calculate client-approved business measures.
- Develop a Streamlit dashboard.
- Produce findings and data quality reports.
- Support a reproducible rebuild on a clean machine.

### 2.2 Out of Scope

- Predictive forecasting.
- Features not requested in the Phase 1 requirements.
- Unapproved changes to client business rules.

## 3. Business Workflow

The proposed business workflow is:

1. Farmers bring jaggery to the agency.
2. Auction and transaction information is recorded.
3. Bids are associated with corresponding lots.
4. Settlement information records bid, weighing, grading and deductions.
5. Farmers may receive payment before the corresponding trader payment is received.
6. Trader receipts are recorded and reconciled.
7. The agency needs to analyze market-price differences, payment delays and pack/grade performance.

The actual field-level workflow will be confirmed against the BRD and monthly source files.

## 4. Proposed Technical Architecture

### 4.1 Processing Flow

```text
CLIENT MONTHLY SOURCE FILES
             |
             v
      SOURCE INVENTORY
             |
             v
      DATA INGESTION
       Python / Polars
             |
             v
      DATA VALIDATION
          Pandera
             |
             v
      ROW-LEVEL AUDIT
             |
             v
     PARQUET DATA STORAGE
             |
             v
       DUCKDB ANALYTICS
             |
       +-----+------+
       |            |
       v            v
  BUSINESS       MARKET DATA
   METRICS       INTEGRATION
       |            |
       +-----+------+
             |
             v
     STREAMLIT DASHBOARD
             |
             v
      FINDINGS & REPORTS
```

This is the proposed architecture. Final implementation details are subject to source inspection and client approval.

### 4.2 Technology Stack

| Layer | Proposed technology | Responsibility |
|---|---|---|
| Programming | Python 3.11+ | Core processing |
| Data processing | Polars or pandas | Loading and transformation |
| Validation | Pandera | Schema and data-quality checks |
| Storage | Parquet | Structured file storage |
| Analytics | DuckDB | Analytical queries |
| Dashboard | Streamlit | Interactive reporting |
| Version control | Git and GitHub | Team collaboration |
| Reproducibility | Docker | Consistent environment |
| Automation | GitHub Actions | Automated checks |

The team will select the final processing library and confirm whether each supporting technology is required.

## 5. Source Data Inventory and Profiling

### 5.1 Source Files

The source archive supplied for Phase 1 is:

`PGA_gul_patti_Dec25_Nov26.zip`

It contains twelve monthly CSV exports covering December 2025 to November 2026.

| Month | Source rows |
|---|---:|
| December 2025 | 580 |
| January 2026 | 594 |
| February 2026 | 604 |
| March 2026 | 442 |
| April 2026 | 327 |
| May 2026 | 249 |
| June 2026 | 126 |
| July 2026 | 116 |
| August 2026 | 128 |
| September 2026 | 241 |
| October 2026 | 323 |
| November 2026 | 524 |
| **Total** | **4,254** |

### 5.2 Source Schema

Profiling confirmed that all twelve files use the same 18 source columns in the same order. No malformed row-length records were found during the structural profiling run.

| No. | Source column | Intended meaning |
|---:|---|---|
| 1 | TXN_NO | Transaction reference |
| 2 | TXN_DATE | Transaction date |
| 3 | TYPE | Transaction type |
| 4 | PARTY_CODE | Party reference |
| 5 | PARTY_NAME | Party name; sensitive |
| 6 | MOBILE | Contact number; sensitive |
| 7 | VILLAGE | Village |
| 8 | VARIETY | Product variety or pack description |
| 9 | GRADE | Product grade |
| 10 | QTY | Recorded quantity |
| 11 | UNIT | Quantity unit |
| 12 | RATE | Recorded rate |
| 13 | AMOUNT | Recorded transaction amount |
| 14 | MARKET | Market |
| 15 | PAY_DATE | Recorded payment date |
| 16 | REMARKS | Source remarks |
| 17 | COMMISSION | Recorded commission |
| 18 | HAMALI | Recorded handling/loading charge |

The ingestion layer adds two provenance fields without changing the original business values:

- `SOURCE_FILE`: original monthly filename.
- `SOURCE_RECORD_NUMBER`: original CSV record number.

These provenance fields are not part of the client's original 18-column schema.

### 5.3 Structural and Completeness Findings

The initial profile identified the following blank-field counts:

| Column | Blank rows | Percentage |
|---|---:|---:|
| REMARKS | 1,758 | 41.33% |
| COMMISSION | 1,550 | 36.44% |
| HAMALI | 1,549 | 36.41% |
| MOBILE | 1,357 | 31.90% |
| MARKET | 1,175 | 27.62% |
| VILLAGE | 843 | 19.82% |
| PAY_DATE | 347 | 8.16% |
| PARTY_CODE | 188 | 4.42% |

No blank values were found in the other ten source columns.

Blank values are retained as source conditions. They are not automatically replaced with zero, default commission, inferred market or other assumed values.

### 5.4 Date and Numeric Profiling

- All 4,254 transaction dates were successfully parsed.
- 347 payment-date values are blank.
- Four payment-date values are invalid calendar dates.
- 45 records have a payment date earlier than their transaction date.
- QTY, RATE and AMOUNT were successfully parsed as positive numeric values in the initial validation run.
- No zero or negative values were identified in those three numeric fields.

These results establish parseability and basic validity; they do not establish that every amount or rate is commercially correct.

### 5.5 Source-Value Preservation

The ingestion process reads the monthly CSV files directly from the ZIP archive.

Original field values are retained as strings in the raw ingestion layer. Numeric conversion, date parsing, normalization and unit conversion are performed as separate processing operations.

The original archive remains unchanged and is excluded from version control.

Any future correction must be implemented as a documented, repeatable rule. No manual editing of the original source files is permitted.

### 5.6 Quantity Standardisation

**Canonical unit:** Quintal (Qtl).

All successfully converted transaction quantities are represented in Quintals in the standardised quantity field.

| Source unit | Conversion rule | Conversion status |
|---|---|---|
| Qtl | Quantity remains unchanged | CONVERTED |
| Kg | Quantity divided by 100 | CONVERTED |
| Box | Conversion held until package weight is confirmed | PENDING_PACKAGE_MAPPING |
| Other or unsupported unit | No conversion applied | UNKNOWN_UNIT |

**Conversion formula:**

1 Quintal = 100 Kilograms.

For kilogram records:

`STANDARD_QTY_QTL = QTY / 100`

The implementation is maintained in `src/harvestiq/units.py`.

**Source-value preservation:**

- Original `QTY` and `UNIT` values are retained.
- Converted quantities are stored in `STANDARD_QTY_QTL`.
- The canonical unit is recorded in `STANDARD_UNIT`.
- Conversion outcomes are recorded in `UNIT_CONVERSION_STATUS`.
- Invalid, zero and negative quantities are flagged as `INVALID_QUANTITY`.
- Unsupported units are not silently converted.

**Box conversion limitation:**

The BRD describes a standard box weight of 30 kg. However, product-variety descriptions such as `Box 1kg` require confirmation before applying a universal conversion. Box records therefore remain pending package mapping until the applicable package weight is verified.

**Validation:**

Automated tests in `tests/test_units.py` cover unchanged Quintal values, kilogram conversion, pending Box conversion, unknown units and invalid quantities.

### 5.7 Interpretation Limitations

The source profile reveals several unresolved business interpretations:

- Blank commission values cannot yet be assumed to mean either 3% or zero.
- Blank hamali values cannot automatically be treated as zero.
- RATE does not explicitly identify its unit; the BRD's rate rule must be applied and tested.
- BOX and product-variety descriptions require careful mapping before quantity conversion.
- Transaction types such as `Sale`, `SALE` and `Vikri` must retain their original values until the approved classification mapping is documented.
- Missing PAY_DATE values prevent complete payment-delay and interest calculations for the affected records.

These items are carried into the risks and decision log. They must not be silently resolved by technical assumptions.

## 6. Proposed Data Model

### 6.1 Design Status

The data model is divided into two layers:

1. **First data-foundation slice:** source registration, raw record preservation, row-level audit and data-quality tracking.
2. **Future analytical layer:** auction, party, payment and public market tables.

The current Python pipeline reads source records and generates profiling, duplicate and quality reports. It does not yet create or populate a relational database.

The structures below are proposed logical and physical designs. They require review and approval before database implementation.

### 6.2 First-Slice Tables

#### Table 1: source_file_manifest

**Purpose:** Maintain an inventory of all source files processed.

**Grain:** One row per source CSV file per ingestion run.

| Column | Proposed type | Description |
|---|---|---|
| source_file_id | BIGINT | Primary key |
| source_file_name | VARCHAR | Original filename |
| reporting_month | DATE | Month represented by the file |
| source_row_count | INTEGER | Number of data records in the file |
| file_checksum | VARCHAR | File integrity identifier |
| ingestion_run_id | VARCHAR | Processing run reference |
| processing_status | VARCHAR | Processing result |
| created_at | TIMESTAMP | Registration timestamp |

**Build logic:**
- Discover CSV files in the supplied ZIP archive.
- Record the original filename and reporting period.
- Count data records.
- Calculate a file checksum for reproducibility.
- Associate the file with an ingestion run.

**Current status:** File discovery and row counting are implemented in the profiling pipeline. Persistent manifest-table storage and checksum tracking are proposed.

#### Table 2: raw_transaction

**Purpose:** Preserve every original transaction record without overwriting source values.

**Grain:** One row per original CSV data record.

| Column | Proposed type | Description |
|---|---|---|
| source_file_id | BIGINT | Source-file reference |
| source_record_number | INTEGER | Original CSV record number |
| TXN_NO | VARCHAR | Original transaction reference |
| TXN_DATE | VARCHAR | Original transaction date |
| TYPE | VARCHAR | Original transaction type |
| PARTY_CODE | VARCHAR | Original party code |
| PARTY_NAME | VARCHAR | Original party name; restricted |
| MOBILE | VARCHAR | Original contact number; restricted |
| VILLAGE | VARCHAR | Original village |
| VARIETY | VARCHAR | Original variety or pack description |
| GRADE | VARCHAR | Original grade |
| QTY | VARCHAR | Original quantity |
| UNIT | VARCHAR | Original unit |
| RATE | VARCHAR | Original rate |
| AMOUNT | VARCHAR | Original amount |
| MARKET | VARCHAR | Original market |
| PAY_DATE | VARCHAR | Original payment-date value |
| REMARKS | VARCHAR | Original remarks |
| COMMISSION | VARCHAR | Original commission |
| HAMALI | VARCHAR | Original handling charge |

**Proposed primary key:** `(source_file_id, source_record_number)`.

**Build logic:**
- Read each CSV file directly from the ZIP archive.
- Preserve the original values as strings.
- Add source filename and original record number as provenance.
- Do not replace missing values with defaults.
- Keep parsing and normalization in separate processing layers.

**Current status:** Raw ingestion and source provenance are implemented in Python. The current records are loaded into the processing pipeline; persistent database storage is not yet implemented.

#### Table 3: row_disposition_audit

**Purpose:** Provide an auditable outcome for every source row.

**Grain:** One row per source record per processing run.

| Column | Proposed type | Description |
|---|---|---|
| audit_id | BIGINT | Primary key |
| source_file_id | BIGINT | Source-file reference |
| source_record_number | INTEGER | Original record reference |
| ingestion_run_id | VARCHAR | Processing run |
| processing_status | VARCHAR | Final row outcome |
| reason_code | VARCHAR | Reason for correction or exclusion |
| correction_details | TEXT | Original and corrected values, if applicable |
| rule_version | VARCHAR | Applied processing-rule version |
| processed_at | TIMESTAMP | Processing timestamp |

Allowed final statuses:

- `LOADED`
- `CORRECTED`
- `SET_ASIDE`

A temporary `PENDING_REVIEW` state may be used while business decisions remain unresolved. It is not a final disposition.

**Build logic:**
- Link every audit entry to its original source row.
- Record the validation and processing result.
- Document every correction and set-aside reason.
- Do not automatically exclude duplicate or suspected test records without an approved rule.

**Current status:** Duplicate and quality flags are generated. Final row-level business dispositions and persistent audit storage are not yet implemented.

#### Table 4: data_quality_issue

**Purpose:** Store validation findings and make exceptions traceable.

**Grain:** One row per detected issue per source record per processing run.

| Column | Proposed type | Description |
|---|---|---|
| issue_id | BIGINT | Primary key |
| source_file_id | BIGINT | Source-file reference |
| source_record_number | INTEGER | Original record reference |
| ingestion_run_id | VARCHAR | Processing run |
| issue_code | VARCHAR | Machine-readable issue |
| severity | VARCHAR | PASS, WARNING or ERROR |
| affected_column | VARCHAR | Relevant source column |
| observed_value | TEXT | Original value associated with issue |
| issue_description | TEXT | Explanation |
| resolution_status | VARCHAR | Open, resolved or accepted |
| created_at | TIMESTAMP | Detection timestamp |

**Build logic:**
- Run validation rules against ingested records.
- Create an issue for each detected exception.
- Preserve the original value and source-row reference.
- Track resolution separately from detection.

**Current status:** Quality assessment and CSV issue reports are implemented. Persistent database storage and issue-resolution tracking are proposed.

### 6.3 Future Analytical Tables

The following tables are part of the proposed target design. They are not part of the current implemented first slice.

| Proposed table | Grain and purpose | Source / build logic |
|---|---|---|
| dim_party | One row per coded party | PARTY_CODE and approved farmer/trader classification |
| dim_pack | One row per approved canonical pack | VARIETY and UNIT mappings, retaining original labels |
| dim_grade | One row per approved canonical grade | GRADE mapping after client confirmation |
| dim_date | One row per calendar date | Generated calendar attributes |
| fact_aavak | One row per validated inbound/arrival transaction | Approved mapping of source transaction types |
| fact_vikri | One row per validated sale transaction | Approved mapping of source transaction types |
| fact_patti | One row per confirmed farmer settlement record | Source mapping and settlement interpretation to be confirmed |
| fact_farmer_payment | One row per actual farmer payment event | Requires confirmed payment-event data |
| fact_trader_receipt | One row per actual trader receipt event | Requires confirmed receipt-event data |
| fact_public_market_daily | One row per date, market and available commodity/grade combination | Verified public market-price and arrivals dataset |
| bridge_lot_transaction_match | One row per approved lot-to-transaction match | Client-confirmed matching rules |

### 6.4 Key Relationships

The proposed first-slice relationships are:

- `source_file_manifest` 1-to-many `raw_transaction`.
- `raw_transaction` 1-to-many `data_quality_issue`.
- `raw_transaction` 1-to-many `row_disposition_audit` across processing runs.

Future analytical relationships will include:

- Party references through coded party identifiers.
- Auction transactions linked to approved pack, grade and date dimensions.
- Lot matching records linked to the relevant source transactions.
- Payment events linked through approved settlement and allocation rules.
- Public market observations linked by date, market, commodity and comparable grade attributes.

### 6.5 Privacy and Key Management

- PARTY_NAME and MOBILE remain restricted to the raw source layer.
- Analytical party tables will use coded identifiers.
- Source-file and source-record references must remain available for audit.
- Natural source references such as TXN_NO must not be assumed unique without validation.
- Primary and foreign key constraints will be enforced when the database layer is implemented.

### 6.6 Design Decisions Still Required

The following must be resolved before the future analytical tables can be finalized:

1. Approved mapping of Aavak, Patti, Purchase, Sale, SALE and Vikri.
2. Whether all source varieties and box descriptions follow the same quantity conversion.
3. The exact relationship between auction lots, bids, patti and trader sales.
4. The meaning of PAY_DATE and availability of separate farmer-payment and trader-receipt dates.
5. The approved public market grade and variety mapping.

No analytical table should silently infer these business relationships.

## 7. Source Row Accounting

### 7.1 Row Accounting Principle

Every source data row must remain traceable to its original monthly file and CSV record number.

The accounting process distinguishes two different outcomes:

1. **Technical ingestion:** whether the source row was successfully read and retained by the processing pipeline.
2. **Final business disposition:** whether the row is approved for analytical use, requires a documented correction, or must be set aside.

Successful ingestion does not automatically mean that a row is approved for business analysis.

### 7.2 Source-to-Pipeline Reconciliation

The initial full-archive pipeline run produced the following results:

| Reconciliation measure | Rows |
|---|---:|
| Source rows discovered across 12 files | 4,254 |
| Records loaded into the processing pipeline | 4,254 |
| Difference between discovered and loaded rows | 0 |

The monthly source counts are:

| Source month | Source rows |
|---|---:|
| December 2025 | 580 |
| January 2026 | 594 |
| February 2026 | 604 |
| March 2026 | 442 |
| April 2026 | 327 |
| May 2026 | 249 |
| June 2026 | 126 |
| July 2026 | 116 |
| August 2026 | 128 |
| September 2026 | 241 |
| October 2026 | 323 |
| November 2026 | 524 |
| **Total** | **4,254** |

All twelve files were structurally profiled with the same 18 source columns. No malformed row-length records were found in the profiling run.

### 7.3 Current Record-Level Quality Outcomes

The pipeline assigned the following quality results:

| Quality result | Records |
|---|---:|
| PASS | 3,858 |
| WARNING | 392 |
| ERROR | 4 |
| **Total assessed** | **4,254** |

The 392 warning records comprise:

- 347 records with a missing payment date.
- 45 records with a payment date earlier than the transaction date.

The four error records contain invalid payment-date values.

These quality categories describe validation results. They do not represent records deleted or excluded from ingestion.

### 7.4 Duplicate and Suspected Test-Record Audit

The duplicate audit identified:

| Finding | Groups | Records represented |
|---|---:|---:|
| Exact duplicate groups | 49 | 100 |
| Transaction-reference conflict groups | 13 | 26 |
| Suspected TEST/DEMO records | Not treated as independent groups | 13 |

The 100 records in exact duplicate groups represent 51 additional occurrences beyond one retained occurrence per group.

All records in the identified groups are preserved in the audit reports. The 13 suspected TEST/DEMO records overlap with transaction-conflict groups.

These findings are candidate flags, not approved exclusion decisions. The counts must not be added to the quality-result counts or to each other as if they represented mutually exclusive records.

### 7.5 Final Business Disposition

At the current implementation stage:

- All 4,254 source rows have been read into the pipeline.
- No source rows have been manually changed.
- Duplicate, conflict and suspected TEST/DEMO candidates have been reported.
- Quality exceptions have been reported.
- No final business-approved set-aside decisions have been applied.
- No final business-approved correction decisions have been applied.

Therefore, the current evidence proves complete technical ingestion and quality assessment, but it does not yet prove final analytical eligibility for every record.

Final disposition requires documented rules and review of the flagged candidates. Until that process is approved, records must remain traceable and must not be silently deleted.

### 7.6 Proposed Row-Level Audit Fields

The proposed audit design will retain:

| Field | Purpose |
|---|---|
| source_file_id | Identifies the registered source file |
| source_record_number | Original CSV record number |
| ingestion_run_id | Identifies the processing run |
| ingestion_status | Records whether ingestion succeeded |
| final_disposition | Records the approved business outcome |
| reason_code | Identifies a correction, exception or set-aside reason |
| correction_details | Records original and corrected values |
| rule_version | Identifies the applied processing rule |
| processed_at | Records processing time |

The final disposition will use:

- `LOADED`: approved for analytical use without correction.
- `CORRECTED`: approved for analytical use after a documented correction.
- `SET_ASIDE`: excluded from analytical use with an approved reason.
- `PENDING_REVIEW`: temporary state while a business decision is outstanding.

`PENDING_REVIEW` is not a final outcome.

### 7.7 Reconciliation Requirement

For every source file and processing run, the final accounting must satisfy:

**Total source rows = LOADED + CORRECTED + SET_ASIDE**

Temporary pending records must be reported separately until resolved. A run cannot be described as having complete final disposition while unresolved rows remain.

The reconciliation must also verify that:

- Every source row has a unique source-file and record-number reference.
- No source row is silently lost between ingestion and disposition.
- Every correction has an original value, corrected value and rule reference.
- Every set-aside row has a specific reason.
- Duplicate and conflict reports remain traceable to the original records.

**Current status:** The 4,254-row technical ingestion reconciliation is complete for the initial run. Persistent row-level disposition tracking and final business-approved reconciliation remain pending.

## 8. Data Validation Strategy

Validation checks will run on every processing execution.

Proposed checks include:

| Validation area | Check |
|---|---|
| Completeness | Required fields are not missing |
| Data types | Values match expected field types |
| Dates | Dates are valid and parseable |
| Duplicates | Duplicate records are detected |
| Test records | Test or sample records are identified |
| Quantities | Quantities follow the approved unit |
| Amounts | Amounts are valid and consistent |
| Relationships | Related records can be reconciled |
| Business rules | Values follow confirmed client rules |

The exact rules and thresholds will be derived from the source files and BRD.

All corrections must be documented. Original source files must remain unchanged.

## 9. Auction and Transaction Matching

The client has clarified the following bid-to-lot matching rule:

- Match on the same date, pack, grade and quantity.
- If multiple records remain unmatched, use the oldest unmatched record.

Settlement slips contain bid, weighing, grading and deduction information.

The implementation will preserve the original records and document how each match is made. Unmatched records and ambiguous matches will be reported rather than silently discarded.

## 10. Public Market Data Integration

The proposed public sources are:

- Agmarknet.
- data.gov.in – Variety-wise Daily Market Prices.

The team will use the public market-data guide to identify the appropriate commodity, market, variety and reporting period.

### 10.1 Market Data Requirements

For each downloaded dataset, record:

- Source name and dataset reference.
- Download date.
- Commodity and market.
- Date coverage.
- Relevant grade or variety attributes, where available.
- Missing market days.
- Original downloaded data.

Public data must not be manually edited.

The final market-price selection and its comparability with the client's colour-grade classification must be verified before benchmarking.

## 11. Business Measures

### 11.1 Auction Fairness

Compare the client's auction price with the relevant same-day Kolhapur yard price for the same colour grade.

**Price Difference = Auction Price − Market Price**

**Percentage Difference = (Price Difference / Market Price) × 100**

Comparisons will only be made when the records are sufficiently comparable. A negative difference alone does not establish unfairness; the report must explain coverage, data limitations and assumptions.

### 11.2 Payment Delay

Measure the time between the farmer payment and the corresponding trader receipt, using the approved matching and allocation rules.

### 11.3 Money Stuck

Measure farmer-funded amounts for which the corresponding trader payment has not yet been received.

The calculation must account for partial payments, multiple receipts and changing outstanding balances where applicable.

### 11.4 Interest Cost

The proposed simple-interest calculation is:

**Interest = Outstanding Principal × Annual Interest Rate × Days / 365**

The client must confirm the applicable interest rate, day-count convention, start/end dates and treatment of partial payments before this is finalized.

### 11.5 Pack and Grade Performance

Analyze relevant measures such as:

- Quantity.
- Sales value.
- Average price.
- Commission or margin, as defined by the client.
- Market-price difference.

Additional measures such as storage return, rejection, moisture, holding stock and net realization will be included only where supported by the BRD and available data.

## 12. Dashboard and Reporting Design

The proposed Streamlit dashboard will contain the following analytical areas:

1. Overall business summary.
2. Auction price and market benchmark comparison.
3. Payment delay and money-stuck analysis.
4. Interest-cost analysis.
5. Pack and grade performance.
6. Data quality and source-row reconciliation.

The findings report will be limited to six pages, and a separate data quality note will document processing outcomes, exceptions and limitations.

Final layouts, filters and report mappings will be checked against the client's report formats.

## 13. Privacy and Data Security

- Farmer identities will be represented using codes in analytical outputs.
- Original client data will be kept separate from public repository content.
- Personal and confidential transaction data must not be committed to GitHub.
- Logs and reports must not expose personal data.
- Access to source files will be restricted to authorized team members.
- Public market data and its download date will be documented.

## 14. Testing and Quality Assurance

The project will include:

- Source file inventory verification.
- Row-count reconciliation.
- Column-level validation.
- Duplicate and test-record checks.
- Correction and exclusion audit checks.
- Auction and payment matching checks.
- Business metric verification.
- Dashboard testing.
- Clean-machine rebuild testing.

Every processing run should produce logs and data quality results.

## 15. Risks, Assumptions and Open Decisions

| Item | Risk / question | Planned handling |
|---|---|---|
| Source formats | Monthly files may differ | Inspect and document each file |
| Missing records | Incomplete source data | Reconcile and report gaps |
| Duplicates | Duplicate transactions may distort metrics | Detect and document |
| Market comparison | Public market grades may not align with client grades | Verify mapping before comparison |
| Payment matching | Partial or ambiguous payments | Apply approved matching rules and report exceptions |
| Interest calculation | Rate and convention not fully confirmed | Obtain client approval |
| Privacy | Sensitive farmer and payment information | Use coded identities and restricted source storage |

### Decision Log

| Decision | Current status |
|---|---|
| Bid-to-lot matching | Client rule received: same date, pack, grade and quantity; otherwise oldest unmatched |
| Settlement slip fields | Bid, weighing, grading and deductions confirmed |
| Interest rate and convention | Pending confirmation |
| Public market dataset and market selection | Pending guide and data verification |
| Source-to-target mapping | Pending source inspection |
| Final database schema | Pending source inspection |

## 16. Implementation Plan

| Stage | Work | Expected output |
|---|---|---|
| 1 | Requirement and source inspection | Source inventory and open questions |
| 2 | Design and approval | Client-reviewed TDD |
| 3 | First data slice | Small end-to-end ingestion and validation demonstration |
| 4 | Full source ingestion | Twelve monthly files processed and reconciled |
| 5 | Market data integration | Documented public market dataset |
| 6 | Analytical layer | Validated tables and business measures |
| 7 | Dashboard and reporting | Streamlit dashboard and reports |
| 8 | Testing and release | Verified release package |

The team will not proceed beyond the first data slice until the client approves the design.

## 17. Release Deliverables

The Phase 1 release is expected to include:

- Tagged source code.
- Dashboard address.
- Processing logs for all twelve months.
- Data quality note.
- Approved technical design document.
- Findings report of no more than six pages.
- Release note.
- Demo video of no more than eight minutes.

The pipeline must be reproducible on a clean machine using one documented command.

## 18. Approval

**Prepared by:** HarvestIQ Project Team  
**Document owner:** To be confirmed by the team  
**Client reviewer:** Snehal Kulkarni  
**Status:** Draft – Pending Team Review and Client Approval

No implementation beyond the first data slice should proceed until client approval is received.

--- 

**End of Document**
