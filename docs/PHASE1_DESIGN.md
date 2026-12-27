# HarvestIQ — Phase 1 Design

**Project:** HarvestIQ — Data Foundation and Market Analytics  
**Client:** Panchganga Gul Adat  
**Location:** Kolhapur, Maharashtra  
**Phase:** Phase 1  
**Document status:** Submitted for client review; approval pending  
**Version:** 1.0

## 1. Purpose and scope

HarvestIQ is intended to organize auction, sales, payment and public market-price information into a reliable data foundation for business analysis. Phase 1 establishes the processing rules and assumptions that must be followed when loading, validating, matching and presenting the relevant records.

This document records the business rules requested by the client for matching farmer patti records to trader sale records, handling blank commission values, and presenting powder grade separately.

## 2. Business matching rules and processing assumptions

### 2.1 Farmer patti to trader sale matching

A farmer's patti record may be matched to a trader sale lot only when **all four** of the following fields match:

1. **Date:** the patti date and trader sale date are the same.
2. **Pack:** the pack value is the same.
3. **Grade:** the grade value is the same.
4. **Quantity:** the quantity is exactly the same.

A record that differs in any one of these four fields is not an eligible match under this rule.

#### Matching procedure

1. Read the farmer patti record and identify its date, pack, grade and quantity.
2. Find trader sale lots with the same date, pack, grade and quantity.
3. Exclude any trader sale lot that has already been matched.
4. If exactly one eligible unmatched lot remains, match the patti to that lot.
5. If more than one eligible unmatched lot remains, select the **oldest unmatched lot first** (first-in, first-out).
6. Mark the selected trader sale lot as matched so it cannot be reused for another patti.
7. If no eligible unmatched lot exists, leave the patti unmatched and make it available for review. Do not force a match.

#### Illustrative example

Suppose a patti has:

| Field | Patti value |
|---|---|
| Date | 10-Dec |
| Pack | 30 kg |
| Grade | A |
| Quantity | 100 |

Two trader sale lots have the same date, pack, grade and quantity. Both satisfy the four-field matching rule. The system selects the older of the two lots, marks it as matched, and does not reuse it. The next patti can only use a different eligible unmatched lot.

> **Ordering detail for confirmation:** The business rule requires the oldest unmatched lot to be selected. The source field that establishes lot age (for example, a sale/lot timestamp or recorded sequence) must be identified during source-data inspection. If two eligible lots have the same age value, the tie-breaking rule must be confirmed with the client before implementation. No tie-breaker is assumed in this design.

### 2.2 Blank commission assumption

When the commission field is blank or missing, HarvestIQ assumes a default commission rate of **3%** for processing.

The source value should remain unchanged in the raw/source record. The applied default should be identifiable in the processed data or audit information so that users can distinguish an original commission value from an assumed value.

This assumption applies only when the commission field is blank or missing; it does not replace a commission value that is present.

> **Calculation detail for confirmation:** The percentage basis and the treatment of non-numeric or invalid commission values are not defined by this assumption and should be confirmed before final calculation logic is implemented.

### 2.3 Powder grade handling

Powder is not compared with the other grades. HarvestIQ handles powder separately and displays it independently on the dashboard.

Powder records must therefore be excluded from cross-grade comparisons involving the other grades. The dashboard should provide a separate powder presentation so that powder values remain visible without being mixed into comparisons across the other grades.

## 3. Data processing and audit expectations

- Preserve original source records; do not silently overwrite source values.
- Keep matched and unmatched records distinguishable.
- Prevent a trader sale lot from being matched more than once.
- Record when the 3% default commission is applied.
- Keep powder separate from cross-grade comparison calculations and dashboard views.
- Record data corrections and processing decisions so they can be reviewed.

## 4. Decision-log references

The following decisions are recorded in `DECISION_LOG.md`:

- **DEC-001:** Patti-to-trader-sale matching criteria and oldest-unmatched-lot selection.
- **DEC-002:** Default 3% commission when commission is blank or missing.
- **DEC-003:** Powder excluded from comparisons with other grades and displayed separately.

All three decisions are marked **Pending Client Confirmation** until the client explicitly approves them.

## 5. Items requiring confirmation before implementation

1. Which source field defines the age/order of a trader sale lot?
2. How should ties be handled when multiple eligible lots have the same age/order value?
3. Is matching always exact-quantity only, or are partial-quantity matches ever permitted?
4. What amount is the 3% commission calculated against?
5. Should invalid but non-blank commission values be rejected, flagged, or handled another way?

These questions do not change the three client-requested rules recorded above. They identify details that are not specified and should not be guessed during implementation.

## 6. Approval status

**Design status:** Submitted for client review.  
**Business-rule decision status:** Pending Client Confirmation.  
**Implementation status:** These rules are documented as design requirements; this document does not claim that application code has implemented or tested them.

---

*HarvestIQ — Turning Auction Data into Business Insights.*
