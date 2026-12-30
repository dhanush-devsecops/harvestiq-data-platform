# HarvestIQ — Phase 1 Decision Log

**Project:** HarvestIQ — Data Foundation and Market Analytics
**Client:** Panchganga Gul Adat
**Phase:** Phase 1
**Document status:** Client business rules confirmed; implementation and remaining details subject to verification
**Version:** 1.1
**Last updated:** 30-Dec-2026

## 1. Decision register

| Decision ID | Decision description | Rationale | Status | Date |
|---|---|---|---|---|
| DEC-001 | Match a farmer patti to a trader sale only when date, pack, grade and quantity are the same. If multiple eligible unmatched lots exist, select the oldest unmatched lot first. Do not reuse a matched lot. | Provides consistent and auditable matching. | Confirmed by Client | 30-Dec-2026 |
| DEC-002 | If commission is blank or missing, assume a commission rate of 3%. Preserve the original source value. | Establishes a consistent default while maintaining source traceability. | Confirmed by Client | 30-Dec-2026 |
| DEC-003 | Keep Powder separate from other grades and display it independently. | Prevents inappropriate comparison between Powder and other grades. | Confirmed by Client | 30-Dec-2026 |
| DEC-004 | Do not include external market-price benchmarking in Phase 1. | The proposed benchmark has not been confirmed by the client. | Confirmed by Client | 30-Dec-2026 |
| DEC-005 | Blank payment date is labelled "Not recorded". Invalid payment dates or dates before the transaction date are labelled "Needs verification". Keep these records visible and do not calculate overdue ageing until verified. | Prevents misleading payment and overdue calculations. | Confirmed by Client | 30-Dec-2026 |
| DEC-006 | Monthly trader statements are deferred to the next release. | Keeps the current release within the agreed scope. | Confirmed by Client | 30-Dec-2026 |

## 2. Decision details and implementation notes

### DEC-001 — Patti-to-trader-sale matching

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

- Replace farmer identifiers in clean tables with stable codes such as F001.
- Keep the mapping between original identifiers and generated codes protected and outside Git.
- Do not expose farmer names, phone numbers or addresses in logs.
- Do not include personal data in repository outputs.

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

---

**Important:** Client confirmation of a business rule does not mean its implementation is complete. Each decision must be verified against the code, processed data and tests before being marked technically complete.

**Current status:** Confirmed business rules documented; implementation verification and remaining clarifications are pending.
