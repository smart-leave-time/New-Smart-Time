# PB05 business rules

Derived from the matching PB05 backlog and the user-confirmed implementation choices. Formal BA sign-off remains pending.

| ID | Rule |
| --- | --- |
| BR01 | Only an authenticated, active manager may submit a manager review. |
| BR02 | The manager must currently manage the employee; a project assignment alone grants no timesheet access. |
| BR03 | Only the latest real Pending review submission may receive a new decision. |
| BR04 | Employees cannot approve or return sheets, including their own. |
| BR05 | Drafts remain private to their owner. |
| BR06 | Approval records the authenticated reviewer account and decision time. |
| BR07 | Return requires a correction reason of 1–2,000 characters after trimming. |
| BR08 | Reject blank, whitespace-only, overlong and NUL-containing reasons. |
| BR09 | An owner can see the correction reason and previous cycle history. |
| BR10 | Only an owner may correct a genuinely returned sheet; ordinary draft behavior stays unchanged. |
| BR11 | A corrected sheet must be resubmitted before another manager decision. |
| BR12 | Approved sheets, including imported approved records, remain read-only. |
| BR13 | One decision per submission; duplicate/stale requests have no additional effect. |
| BR14 | Only opening hours, explicitly confirmed final hours and manual hours contribute. Unconfirmed/rejected suggestions contribute zero. |
| BR15 | Manager approval never changes recorded entries or their hours. |
| BR16 | Submission totals, entry snapshots, review reasons, reviewer accounts and decision times remain immutable and protected from deletion/replacement. |
| BR17 | An approval form for an older submission cannot approve a newer resubmission. |
| BR18 | Decision writes recheck reporting relationship, status and cycle ID under the SQLite write lock. |
| BR19 | Review insertion and matching status change succeed or fail together. |
| BR20 | PB03/PB04 hour limits, calculations, warnings and readiness rules still apply to corrections and resubmission. |

A database with forged historical imports is diagnosed, not silently repaired. Database constraints protect integrity; the Django permission checks supply the signed-in actor identity. An arbitrary external database administrator is not an authenticated portal user.
