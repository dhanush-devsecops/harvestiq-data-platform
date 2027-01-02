# HarvestIQ — Phase 1 Decision Log

**Project:** HarvestIQ — Data Foundation and Market Analytics
**Client:** Panchganga Gul Adat
**Phase:** Phase 1
**Document status:** Client business rules confirmed; implementation and remaining details subject to verification
**Version:** 1.3
**Last updated:** 31-Dec-2026

## 1. Decision register

| Decision ID | Decision description | Rationale | Status | Date |
|---|---|---|---|---|
| DEC-001 | Match a farmer patti to a trader sale only when date, pack, grade and quantity are the same. If multiple eligible unmatched lots exist, select the oldest unmatched lot first. Do not reuse a matched lot. | Provides consistent and auditable matching. | Confirmed by Client | 30-Dec-2026 |
| DEC-002 | If commission is blank or missing, assume a commission rate of 3%. Preserve the original source value. | Establishes a consistent default while maintaining source traceability. | Confirmed by Client | 30-Dec-2026 |
| DEC-003 | Keep Powder separate from other grades and display it independently. | Prevents inappropriate comparison between Powder and other grades. | Confirmed by Client | 30-Dec-2026 |
| DEC-004 | Do not include external market-price benchmarking in Phase 1. | The proposed benchmark has not been confirmed by the client. | Confirmed by Client | 30-Dec-2026 |
| DEC-005 | Blank payment date is labelled "Not recorded". Invalid payment dates or dates before the transaction date are labelled "Needs verification". Keep these records visible and do not calculate overdue ageing until verified. | Prevents misleading payment and overdue calculations. | Confirmed by Client | 30-Dec-2026 |
| DEC-006 | Monthly trader statements are deferred to the next release. | Keeps the current release within the agreed scope. | Confirmed by Client | 30-Dec-2026 |
| DEC-007 | Assign one consistent anonymised ID to each individual farmer across all transaction types. Do not merge different individuals or assign farmer IDs to traders. | Ensures consistent farmer identification while protecting individual privacy and preventing incorrect identity merging. | Farmer-ID rule confirmed; Transaction Role Mapping Pending | 31-Dec-2026 |
## 2. Decision details and implementation notes

### DEC-001 — Patti-to-trader-sale matching
**Row handling requirement:**

No transaction row will be set aside, silently excluded or force-matched based on a guess. Records without an eligible match or with missing, invalid or ambiguous matching information will remain visible and unmatched for review.

- Required matching fields: same date, same pack, same grade and same quantity.
- Only unmatched trader sale lots are eligible.
- When multiple eligible lots exist, select the oldest unmatched lot first.
- A matched lot must not be reused.
- Leave a patti unmatched if no eligible lot exists.
- Do not assume partial-quantity matching.

**Open details:**
- Confirm which source field defines lot age/order.
- Confirm how ties between equally old lots should be resolved.
- Partial-quantity matching is not included unless separately approved.

### DEC-002 — Blank commission default

- Blank or missing commission: assume 3%.
- Preserve the original raw/source value.
- Record when the default is applied in processed data or audit information.

**Open details:**
- Confirm the calculation basis for the 3% commission.
- Confirm treatment of invalid non-blank commission values.

### DEC-003 — Powder grade presentation
**Implementation assumption:**

This separate treatment of Powder is an explicit client-confirmed business assumption and must be maintained in dashboard presentation and analytical comparisons.

- Powder must not be compared with other grades.
- Handle Powder separately.
- Display Powder independently on the dashboard.

### DEC-004 — External market-price benchmarking

- External market-price comparison is excluded from Phase 1.
- Do not implement the proposed Kolhapur yard benchmark.
- Do not calculate comparisons against external market prices unless the client separately approves this scope.

### DEC-005 — Payment-date handling

- Blank PAY_DATE: display as "Not recorded".
- Invalid PAY_DATE: display as "Needs verification".
- PAY_DATE earlier than TXN_DATE: display as "Needs verification".
- Keep affected records visible in the processed data.
- Do not calculate overdue ageing for unverified payment dates.
- Preserve the original source date values for auditability.

### DEC-006 — Monthly trader statements

- Monthly trader statements are deferred to the next release.
- They are not part of the current Phase 1 implementation scope.

### DEC-007 — Farmer identity anonymisation

- Each individual farmer must receive one consistent anonymised ID across all transaction types.
- The same farmer must retain the same ID wherever that individual appears.
- Different individuals must never be merged into one farmer identity.
- Traders must not receive farmer IDs.
- Preserve the original identity mapping in a protected local file outside Git.
- Do not expose farmer names, phone numbers or addresses in logs, processed outputs or repository files.

**Open details:**
- Confirm which transaction types represent farmers and which represent traders.
- On 31-Dec-2026, Snehal reconfirmed that the transaction-type mapping is not yet confirmed and that she will check with Vinayak Joshi (Munim).
- Keep the farmer/trader transaction-type mapping as an open assumption until Snehal provides confirmation.
- Do not perform production farmer-ID assignment until the farmer/trader transaction roles are confirmed and identity resolution is sufficiently verified.
- Once confirmed, assign one stable anonymised ID to each individual farmer across all transaction types. Never merge different people or assign farmer IDs to traders.
## 3. Additional implementation constraints and open decisions

### Quantity standardisation

- Canonical reporting unit: Quintal (Qtl).
- Kilograms can be converted to quintals using 1 Qtl = 100 kg.
- Do not automatically convert every Box record using a 30 kg assumption.
- Box package-weight mappings require client clarification before conversion.
- Preserve original quantity and unit values for traceability.

**Open details:**
- Confirm package weights for Box records, including 1 kg, 30 kg and other varieties.
- Confirm treatment of Bucket, Cube, Ghan and other package descriptions.

### Farmer privacy

- Replace farmer identifiers in clean tables with stable anonymised codes such as F001.
- Assign one consistent ID to each individual farmer across all transaction types.
- Never merge different individuals or assign farmer IDs to traders.
- Keep the original-to-anonymised identity mapping protected and outside Git.
- Do not expose farmer names, phone numbers or addresses in logs, processed outputs or repository files.
- Do not assign production farmer IDs until transaction type roles and identity resolution are verified.

**Open details:**
- Transaction type mapping is awaiting confirmation from Vinayak Joshi (Munim), through client Snehal.
- Resolve conflicting source identifiers without automatically merging individuals.
- Determine a safe identity-resolution approach for records with missing or conflicting source codes.
### Other business-rule clarifications

The following details remain open until confirmed:

- Transaction type mappings.
- Treatment of invalid non-blank commission values.
- Commission calculation basis.
- Mandatory fields and exception handling.
- Hamali calculation and treatment.
- Amount reconciliation exceptions.
- Source-field ordering for FIFO matching.

## 4. Approval record

| Reviewer | Review result | Date | Comments |
|---|---|---|---|
| Client — Snehal | Business rules confirmed through client feedback | 30-Dec-2026 | Individual decisions recorded above. Remaining details require clarification where specified. |
| Project team | Implementation verification pending | — | Confirm implementation and test results before marking technical completion. |

## 5. Change history

| Version | Date | Change |
|---|---|---|
| 1.0 | 27-Dec-2026 | Initial Phase 1 decision log prepared from client feedback. |
| 1.1 | 30-Dec-2026 | Updated confirmed business rules, excluded unapproved market benchmarking, documented payment handling, deferred trader statements and recorded quantity/privacy constraints. |
| 1.2 | 30-Dec-2026 | Added client clarification on consistent farmer anonymised IDs, prohibited merging different individuals or assigning farmer IDs to traders, and recorded transaction role mapping as pending Munim confirmation. |
| 1.3 | 31-Dec-2026 | Recorded Snehal's reconfirmation that transaction-type mapping remains open pending Vinayak Joshi's confirmation; farmer-ID assignment remains on hold. |
| 1.4 | 02-Jan-2027 | Clarified row-handling restrictions under DEC-001 and explicit Powder presentation assumption under DEC-003. |
---

**Important:** Client confirmation of a business rule does not mean its implementation is complete. Each decision must be verified against the code, processed data and tests before being marked technically complete.

**Current status:** Confirmed business rules documented; implementation verification and remaining clarifications are pending.

## Dashboard Access Control – Client Confirmed

**Decision status:** Client confirmed
**Confirmed by:** Snehal Kulkarni
**Date:** 30 December 2026

### 1. Staff Dashboard

Staff users may access the dashboard and view overall outstanding totals.

Staff users must not see:
- Trader names associated with outstanding balances.
- Individual trader-wise outstanding amounts.
- Trader-specific outstanding ageing details.
- Trader-level financial information through summary cards, tables, reports or exports.

### 2. Partners-Only Dashboard

Partners with authorised access may view:
- Individual trader names.
- Each trader's outstanding amount.
- How long each outstanding amount has been outstanding.

### 3. Access Restrictions

- The partners-only dashboard must not be visible or accessible to staff login.
- Trader-level financial data must be protected at the data-access and application levels.
- Staff must not be able to retrieve restricted information through direct page URLs, summary cards, reports or exports.
- Export permissions must follow the same access restrictions as dashboard views.

### 4. Implementation Requirement

Implement role-based access control for staff and partners.

Verify access using separate staff and partner accounts. Confirm that staff cannot retrieve trader-specific outstanding information, including through exports or direct requests.
