# Validation by layer

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

| Boundary | Enforcement | Failure or test |
| --- | --- | --- |
| URL and role | views.py 305–313, 528–531. Employee only, never cached. GET and POST only. | Anonymous redirect, wrong role 403, unsupported method 405. T27 and T49. |
| Request | CSRF middleware and send_week.html 74–77. GET computes the review without writing. | No token on a valid session gives 403. T49. |
| Ownership | permissions.py 5–18 and submission.py 182–191. Query through the current employee and validate the linked account. | Foreign or missing reference refused uniformly. T25 T49. |
| Eligibility | entries.py 22–37 and submission.py 53–59. Re-read the component total and state. | Zero or mismatch refused. T31 T35. |
| Version | submission.py 126–147. Compare against a fresh signature built from trusted data. | No valid version means review again. T23 T24 T26 T27 T43 T44. |
| Transition | Conditional UPDATE in transaction. Event insert uses same total and time. | Conflicting work or duplicate send cannot create another event. T40 T51 T52. |
| Model and SQLite | Timesheet.clean, TimesheetSubmission.clean, 0007 and 0008 enforce the persistence boundary. | Invalid updates, deletes and bulk writes fail. T05–T17. |
| Admin | Read-only fields and permission hooks. No write through the timesheet page. | Even a forced privileged POST returns 403. T45. |
| Recovery | views.py 530–565. Bounded retries only on lock failures before commit. Log attempt count and exception class. | Neutral notice when uncertain. T18–T22 T46 T48. |

See the [role matrix](../01-Requirements/Access-Rules.md) and [database changes](Database-Changes.md).
