# PB05 data dictionary

| Record/field | Meaning and integrity |
| --- | --- |
| Timesheet.status | Existing draft/pending_review/rejected/approved values. Rejected displays Needs correction. |
| Timesheet.total_hours | Current opening + confirmed final + manual hours, two decimals, maximum 168. |
| TimesheetSubmission.id | Immutable cycle identity; every resubmission adds a new event. |
| TimesheetSubmission.timesheet | PROTECT link to the same employee/week record. |
| TimesheetSubmission.submitted_by / submitted_at | Original sender account and transition time. |
| TimesheetSubmission.total_hours | Immutable amount sent on this cycle, unaffected by later corrections. |
| SubmissionSnapshot.submission | One-to-one primary key/PROTECT link to the event. |
| SubmissionSnapshot.data | JSON opening_hours, suggestions and manual arrays, ordered by row ID. Includes source identity/details and final decisions/hours. Decimal quantities are strings. |
| SubmissionSnapshot.captured_at | Real snapshot capture time; normally submission time. |
| SubmissionSnapshot.captured_from_migration | True only for an honest capture of already-locked PB04 records during migration. |
| TimesheetReview.submission | Unique one-to-one/PROTECT link; prevents duplicate decisions and binds the exact cycle. |
| TimesheetReview.reviewed_by | Original authenticated manager account, PROTECT from deletion. |
| TimesheetReview.reviewed_at | Real decision time; cannot precede submission or be in the future. |
| TimesheetReview.decision | approved or rejected; rejected displays Needs correction. |
| TimesheetReview.reason | Empty on approval; trimmed, nonblank, up to 2,000 characters on return. NUL rejected. |

No manager identity is copied onto the timesheet: authorization follows the current EmployeeProfile.manager, while a historical review retains its original reviewer. No personal credentials are stored in sample workbooks or QA evidence.
