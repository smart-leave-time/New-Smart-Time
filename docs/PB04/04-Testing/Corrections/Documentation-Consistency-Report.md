# Current and historical evidence

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

The revised and original product workbooks share the same two criteria as Jira MPMT-10. The earlier PB03 roadmap assigns later work differently. Use the current PB04 scope of submission and locking. Approval and return are separate. The completion brief defines 18 working rules. Business-owner decisions remain visible in [Business Rules](../../01-Requirements/Business-Rules.md).

| Earlier statement | Verified correction |
| --- | --- |
| Migration 0007 still required | Already applied before corrections. Forward migration 0008 applied after a verified backup and rehearsals. |
| Submission history permanently protected by 0007 | 0007 prevents updates. The 0008 insert and delete checks complete the event protection. |
| Only interface controls protect the parent | The new model check and SQLite guards protect the event-backed parent. |
| Original signature covered every field | Now signs identities, week, recipient, inputs, work and warning text from a consistent read. |
| All database errors produced safe feedback | Two simulations originally produced 500. Now known rollback, uncertainty and success have separate handling. |
| 286 tests and only developer screenshots | All original test names retained. 314 passed in four runs, 21 automated Chrome observations and six paired review widths. No independent sign-off. |
| Changes uncommitted on the correction branch | Code is locally committed through 08a996e on feature/pb04-timesheet-submission. Publication awaits approval. |

The original examples from 17 December remain in Evidence under pb04-*. The old 375 px screenshot shows E03. The new paired captures use E01 and are separate from the original examples. The completion brief records 16 of 20 earlier passes. The original line-by-line scoring sheet was unavailable for comparison. PB04-01 to PB04-20 are local identifiers. The Before column maps baseline tests and defect replays to these checks. It does not reproduce independent ratings. All 20 current checks passed in developer verification. An exact percentage change from the historical audit remains unverified. No story-wide percentage or sign-off is inferred.
