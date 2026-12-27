# HarvestIQ — Phase 1 Decision Log

**Project:** HarvestIQ — Data Foundation and Market Analytics  
**Client:** Panchganga Gul Adat  
**Phase:** Phase 1  
**Document status:** Submitted for client review; approval pending  
**Version:** 1.0

## Decision register

| Decision ID | Decision description | Rationale | Status | Date |
|---|---|---|---|---|
| DEC-001 | Match a farmer patti to a trader sale only when date, pack, grade and quantity are all the same. If more than one eligible unmatched lot fits, select the oldest unmatched lot first and do not reuse a matched lot. | Establishes a consistent, auditable matching rule and avoids matching a trader sale lot more than once. | Pending Client Confirmation | 27-Dec-2026 |
| DEC-002 | If the commission field is blank or missing, assume a commission rate of 3%. Preserve the original source value and record when the default is applied. | Provides a documented default for records that do not contain a commission value while retaining traceability to the source. | Pending Client Confirmation | 27-Dec-2026 |
| DEC-003 | Do not compare powder with the other grades. Handle powder separately and display it independently on the dashboard. | Prevents powder from being mixed into comparisons across the other grades and keeps its results separately visible. | Pending Client Confirmation | 27-Dec-2026 |

## Decision details and implementation notes

### DEC-001 — Patti-to-trader-sale matching

- Required matching fields: same date, same pack, same grade and same quantity.
- Only unmatched trader sale lots are eligible.
- When multiple eligible lots exist, choose the oldest unmatched lot first.
- Mark a selected lot as matched to prevent reuse.
- Leave a patti unmatched if no eligible lot exists; do not force a match.

**Open detail:** Confirm which source field defines lot age/order and how equal-age ties are resolved. Confirm whether partial-quantity matching is ever allowed; this log currently records the client's same-quantity rule and does not assume partial matching.

### DEC-002 — Blank commission default

- Blank or missing commission: assume 3%.
- Do not overwrite the original raw/source value.
- Record that the default was applied in processed data or audit information.

**Open detail:** Confirm the calculation basis for the 3% rate and the treatment of invalid non-blank values.

### DEC-003 — Powder grade presentation

- Powder is not compared with the other grades.
- Powder is handled separately.
- Powder is displayed independently on the dashboard.

## Approval record

| Reviewer | Review result | Date | Comments |
|---|---|---|---|
| Client — Snehal | Pending | — | Awaiting client review and explicit approval |
| Project team | Pending | — | Team review to be recorded |

## Change history

| Version | Date | Change |
|---|---|---|
| 1.0 | 27-Dec-2026 | Initial Phase 1 decision log prepared from client feedback. |

---

**Important:** These entries document the client's requested rules. They must remain marked **Pending Client Confirmation** until Snehal explicitly approves them.
## Open Items – First Slice

- Timeline for the first slice: Open / Not yet decided.
- First-slice deliverables: Open / Not yet decided.
- Scope restriction: Work is limited to the approved Phase 1 design.
- Next-step approval: Do not proceed until explicit approval
  is received from Snehal.

Status: Awaiting timeline, deliverables, and further instructions.
