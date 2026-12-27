# HarvestIQ — Amount Reconciliation Investigation

**Project:** Phase 1 — Data Foundation and Market Analytics  
**Source:** PGA_gul_patti_Dec25_Nov26.zip  
**Investigation date:** 26 December 2026  
**Status:** Investigation — Business interpretation pending

## 1. Objective

Investigate whether source AMOUNT values agree with an
expected amount calculated using the quantity and rate
conversion rules described in the BRD.

This investigation does not modify source records.

## 2. Source coverage

- Monthly CSV files: 12
- Total source records: 4,254
- Transaction categories: Aavak, Patti, Purchase, SALE, Sale, Vikri
- Units observed: Qtl, Box, Kg

## 3. Diagnostic calculation

The provisional comparison used:

- Qtl: quantity remains unchanged.
- Kg: quantity divided by 100.
- Box: quantity multiplied by 0.30 quintals.
- Rate below ₹200: multiplied by 100 to obtain a
  provisional per-quintal rate.
- Rate ₹200 or above: treated as per-quintal rate.

Expected amount:

Expected Amount = Quantity in Quintals × Rate per Quintal

This calculation is a diagnostic interpretation of the
BRD rules, not an approved replacement for source AMOUNT.

## 4. Reconciliation results

| Difference | Records |
|---|---:|
| Within 0.1% | 3,618 |
| Above 0.1%, up to 1% | 491 |
| Above 1%, up to 5% | 0 |
| Above 5% | 145 |
| Total | 4,254 |

145 records exceed the 5% difference threshold.

These records occur across all 12 monthly source files
and multiple transaction types and units.

## 5. Observed ratio patterns

Recurring approximate ratios include:

- 1.10
- 0.90
- 0.10
- 10.00

Other ratios also occur, including approximately 3, 6,
15, 24 and 30.

These are observations only. They do not establish
commission, tax, hamali, deductions or another business
adjustment.

## 6. Variety and unit observations

Discrepancies appear across multiple varieties, including:

- 1 kg
- 30 kg
- Box 1kg
- Bucket
- Cube
- Ghan
- Granule
- Pavdar
- Powder
- Ravva
- Rawa

Therefore, the observed discrepancies cannot currently
be attributed to one variety alone.

## 7. Unresolved business and data questions

1. Does the 30 kg conversion apply to every Box record,
   including 1 kg and Box 1kg varieties?
2. What is the precise meaning of AMOUNT for each
   transaction category?
3. Are any additional charges or deductions included
   in AMOUNT?
4. Are the recurring 10% and 90% patterns connected
   to a documented business rule?
5. Are the unusual ratios caused by source-entry errors,
   unit interpretation or other transaction semantics?
6. Does the rate-below-₹200 rule apply consistently
   to every transaction category?

## 8. Implementation safeguards

Until the business interpretation is established:

- Preserve original AMOUNT, RATE and QTY.
- Do not overwrite source values.
- Keep expected amount as a separate diagnostic measure.
- Flag discrepancies for review.
- Do not automatically add or subtract 10%.
- Do not assume blank charges are zero.
- Do not use unresolved amounts for finalized financial
  reporting without an approved treatment.

## 9. Current conclusion

The provisional amount calculation agrees within 1%
for 4,109 of 4,254 records.

However, 145 records differ by more than 5%.
The reason for these differences remains unresolved.

The amount calculation must not be finalized until
transaction semantics and applicable unit rules have
been verified.

**Decision status:** Pending business interpretation.
