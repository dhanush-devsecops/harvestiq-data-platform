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

## 5. Source Data Inventory

The client has provided twelve monthly source files, along with the BRD, report formats and public market-data guide.

The following information will be recorded for each source:

| Attribute | Description |
|---|---|
| Source file name | Original file name |
| Reporting period | Month and year covered |
| File format | Actual format identified during inspection |
| Sheet/table name | Actual source sheet or table |
| Source row count | Number of original data rows |
| Column names | Original field names |
| Processing status | Pending, processed or failed |
| Notes | Missing fields or structural issues |

The actual source columns and formats are pending inspection. No final database schema will be assumed before that inspection.

## 6. Proposed Data Model

The following are logical entities for discussion. They are not yet approved physical database tables.

| Logical entity | Purpose |
|---|---|
| Source Files | Register all incoming files |
| Source Row Audit | Track the processing outcome of every source row |
| Farmers | Represent farmers using non-identifying codes |
| Traders | Represent trader records |
| Auction Lots | Represent lots offered for auction |
| Bids / Auction Results | Represent bid and auction outcomes |
| Sales / Settlements | Represent confirmed sale and settlement details |
| Farmer Payments | Track payments made to farmers |
| Trader Receipts | Track payments received from traders |
| Market Prices | Store public market-price observations |
| Data Quality Issues | Record validation failures and reasons |

### 6.1 Relationships to Verify

- A source file contains multiple source records.
- Source records must retain traceability to their original file and row number.
- Auction bids must be associated with the correct lot.
- Payment records must be matched using approved business rules.
- Market prices must be comparable by date and colour grade, with other relevant commodity and market attributes verified.

Primary keys, foreign keys, field types and cardinalities will be documented after source inspection.

## 7. Source Row Accounting

Every source row must have exactly one final processing outcome:

1. **Loaded:** Record passes validation and is included in the analytical pipeline.
2. **Loaded with correction:** Record is included after a documented, traceable correction.
3. **Set aside:** Record is excluded with a specific reason.

### 7.1 Proposed Audit Information

| Field | Purpose |
|---|---|
| source_file_id | Identifies the source file |
| source_row_number | Original row position |
| processing_status | Loaded, corrected or set aside |
| correction_details | Documents any correction |
| rejection_reason | Explains why a row was set aside |
| processed_at | Records processing time |

### 7.2 Reconciliation Rule

For each source file:

**Total source rows = Loaded rows + Corrected rows + Set-aside rows**

The team will verify that counts reconcile for every monthly file and across all twelve files.

Duplicates and test records will be identified and listed separately in the data quality output, with their final processing outcome recorded.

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
