
# HarvestIQ – Task 2 Implementation Approach

**Project:** HarvestIQ – Data Foundation and Market Analytics
**Client:** Panchganga Gul Adat, Kolhapur
**Prepared by:** LogicVeda Team 14
**Date:** 30 December 2026
**Status:** Revised approach prepared for client review and approval

---

## 1. Objective

The objective of Task 2 is to establish a traceable and auditable process for loading and classifying every raw transaction record.

Every raw transaction row must receive exactly one final status:

- `loaded`
- `loaded_with_correction`
- `set_aside`

No raw record will be silently deleted or excluded.

The initial source contains 4,254 transaction rows across 12 monthly CSV files. The final row accounting will be verified against the actual source records.

## 2. Row Identification and Traceability

The existing ingestion pipeline assigns two source-reference fields to every imported transaction row:

- `SOURCE_FILE`: original CSV filename.
- `SOURCE_RECORD_NUMBER`: data-row position within the original CSV file, starting at 1 and excluding the header.

Together, these fields identify the original source row and provide a traceable reference for audit, correction and review.

The source reference remains consistent across pipeline runs provided the original source files and their row ordering remain unchanged.

Original source values will be preserved. Every correction or set-aside decision must reference the corresponding `SOURCE_FILE` and `SOURCE_RECORD_NUMBER`.

A separate `raw_row_id` has not yet been implemented. It may be introduced later if required by the final classification and audit design.

## 3. Row Classification Process

The following three statuses are the proposed Task 2 business classifications. They are not yet implemented in the application. Existing quality statuses (`PASS`, `WARNING`, and `ERROR`) will remain separate.

### 3.1 Loaded

Use `loaded` when the original row is retained without applying a business-data correction.

Missing or unresolved values will remain visible and will not automatically cause a row to be excluded.

### 3.2 Loaded with Correction

Use `loaded_with_correction` when an approved and documented correction is applied.

The proposed correction audit record must contain:

- `SOURCE_FILE`.
- `SOURCE_RECORD_NUMBER`.
- Original value.
- Applied value.
- Field corrected.
- Reason for correction.
- Applicable business rule.

For blank commission values, the client-confirmed default rate of 3% will be used. The original blank source value must be preserved, and the applied default must be recorded in the correction audit.

The commission calculation basis remains open and must be confirmed before calculating commission amounts.

### 3.3 Set Aside

Use `set_aside` only when there is a specific, documented and justified reason supported by an approved rule or client confirmation.

The proposed set-aside record must include:

- `SOURCE_FILE`.
- `SOURCE_RECORD_NUMBER`.
- Set-aside reason.
- Supporting evidence or approval reference.

Suspected duplicates and suspected test records will not be set aside merely because they appear unusual. They will remain traceable until the classification criteria are confirmed.

The classification and audit mechanisms described in this section are proposed work and require implementation and testing.

## 4. Patti-to-Trader-Sale Matching Rule

The client-confirmed matching rule will be applied to farmer patti and trader-sale records using the following steps:

1. Take one farmer's patti record and identify its transaction date, pack, grade and quantity.
2. Find the corresponding candidate trader-sale records.
3. Compare the transaction date. It must be the same on both records.
4. Compare the pack. It must be the same on both records.
5. Compare the grade. It must be the same on both records.
6. Compare the quantity. It must be the same on both records.
7. A trader-sale record is eligible only when all four conditions (same date, pack, grade and quantity) are satisfied.
8. If more than one eligible unmatched lot fits, select the oldest unmatched lot.
9. After matching, mark the selected lot as matched so it cannot be reused for another patti.
10. Record the source references and matching result so the decision can be traced and audited.

No partial quantity matching or alternative matching rule will be assumed without client approval.

The oldest-unmatched-lot selection rule is client-confirmed. However, the source field or ordering method used to determine which eligible lot is oldest remains an open technical decision in the Decision Log. No FIFO ordering field will be assumed until this is clarified and approved.

If the required values are missing, invalid or ambiguous, or no eligible matching sale is found, the record will remain unmatched and visible for review. No row will be force-matched, silently excluded or set aside based on a guess.
## 5. Commission Rule

The client has confirmed that a blank commission value must be assumed to be 3%.

Implementation:

- Preserve the original blank commission value.
- Apply 3% as the assumed commission.
- Record the applied value and reason.
- Identify the record as corrected.
- Do not silently overwrite the source value.

The commission calculation basis and treatment of other invalid nonblank commission values remain subject to clarification unless separately confirmed.

The blank commission assumption of 3 per cent is recorded in the Decision Log as an explicit business assumption.

## 6. Powder and Grade Handling

Powder must be treated separately from other grades.

- Powder will not be compared with other grades.
- Powder records will be maintained separately in analytical comparisons.
- Powder will be displayed independently on the dashboard.
- No cross-grade comparison will be performed for powder.
This treatment is recorded in the Decision Log as an explicit business assumption.

## 7. Open Assumptions and Decision Log

All unresolved business rules will be recorded in `docs/DECISION_LOG.md`.

Unresolved items include:

- Duplicate transaction classification criteria.
- Ambiguous date interpretation.
- Mandatory fields by transaction type.
- Hamali calculation and interpretation.
- Rate and amount reconciliation rules.
- Test/demo record confirmation.
- Other unresolved source-data mappings.
- Farmer/trader transaction-type mapping, pending confirmation from Vinayak Joshi (Munim) through Snehal.
- Farmer identity resolution where source identifiers are missing or conflicting. Do not assign production farmer IDs until transaction roles are confirmed.
- Source-field mapping for the client-defined pack matching condition.
- Source-field representation and identification rule for Powder.

No row will be set aside based on an unconfirmed assumption.

Until a rule is confirmed, original values will be preserved and affected records will remain visible with appropriate review flags.

The matching rule, the 3 per cent blank commission assumption and the separate treatment of Powder are recorded in the Decision Log. These assumptions will remain traceable, and no transaction row will be set aside based on a guess or an unconfirmed assumption.

## 8. Payment-Date Handling

Payment-date values will remain traceable.

- Blank payment date: display as `Not recorded`.
- Invalid payment date: mark as `Needs verification`.
- Payment date before transaction date: mark as `Needs verification`.
- Affected rows will remain visible.
- Overdue ageing will not be calculated for unverified payment dates.

## 9. Quantity Standardisation

The canonical quantity unit is Quintal (Qtl).

The existing quantity-standardisation module implements the following:

- Qtl values are retained in Qtl.
- Kg values are converted to Qtl using 100 Kg = 1 Qtl.
- Original `QTY` and `UNIT` source values are preserved.
- Converted values are stored separately in `STANDARD_QTY_QTL` and `STANDARD_UNIT`.
- Conversion outcomes are recorded in `UNIT_CONVERSION_STATUS`.

The existing module also handles unresolved values:

- Box values are marked `PENDING_PACKAGE_MAPPING`.
- Unknown units are marked `UNKNOWN_UNIT`.
- Invalid quantities are marked `INVALID_QUANTITY`.

Box values will require an approved package-weight mapping before conversion. No universal Box weight will be assumed without confirmation.

The existing quantity-standardisation logic has automated tests. Integration with the proposed Task 2 row-classification and correction-audit process remains pending.

## 10. Dashboard Access and Financial Data Visibility

The client has confirmed two separate access levels.

### 10.1 Staff Dashboard

Staff users may view:

- Overall outstanding totals only.

Staff users must not view:

- Trader names associated with outstanding balances.
- Individual trader-wise outstanding amounts.
- Trader-specific outstanding ageing details.
- Trader-level debt information through summary cards, tables, reports or exports.

### 10.2 Partners-Only Dashboard

Authorised partners may view:

- Individual trader names.
- Each trader's outstanding amount.
- How long each outstanding amount has been outstanding.

### 10.3 Access Restrictions

- The partners-only view must not be accessible through staff login.
- Role-based access must be enforced at the application and data-access levels.
- Direct page URLs and export requests must enforce the same permissions.
- Staff must not be able to retrieve partner-only information through hidden dashboard components, summary cards, reports or exports.
- Separate staff and partner accounts will be used for access testing.

This is a client-confirmed requirement. Technical implementation and testing remain pending.

## 11. Validation and Final Row Accounting

Final verification will confirm:

1. Every raw source row is uniquely traceable using the combination of `SOURCE_FILE` and `SOURCE_RECORD_NUMBER`.
2. Every raw row receives exactly one permitted status.
3. No row has a blank status.
4. No row is counted in more than one final status.
5. The sum of all three status counts equals the total number of raw source rows.
6. Every correction has its source reference, original value, applied value and reason.
7. Every set-aside record has its source reference and a specific documented reason.
8. All unresolved records remain traceable.
9. Duplicate and matching decisions can be audited.
10. Staff and partner access restrictions are tested separately.

The final accounting check will use:

`Total raw rows = loaded + loaded_with_correction + set_aside`

## 12. Approval Gate

This document describes the proposed implementation approach.

Client confirmation of individual business rules does not constitute approval of the complete Task 2 implementation approach.

The revised approach will be submitted to Snehal for review and approval before final row classification begins.

No unapproved business rule will be used to make irreversible data decisions.

---

**Document status:** Revised approach prepared for client review.
**Implementation status:** Pending review and approval.
