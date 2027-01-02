# PB05 validation and access implementation

Every timesheet read starts with `visible_timesheets`. Manager decisions additionally use `role_required('manager')` and `require_POST`; employee corrections use the employee role and owned returned evidence. CSRF middleware stays enabled. Staff history administration is read-only.

ReviewDecisionForm validates a bounded integer submission ID, approve/return choice, reason length and explicit confirmation. The service checks these business facts again, derives the reviewer from the session, compares the latest event ID, checks recorded/submitted totals and requires pending state. Approval, but not return, is also refused when a day has more than 24 recorded hours; the database has no such rule. SQLite repeats identity, time, reason, uniqueness and state checks for bulk/direct writes.

PB03 EntryForm/ManualEntryForm validate positive two-decimal hours, permitted source-project choices and dates in the week. Correction forms also carry a signed token binding the returned cycle, saved totals/timestamp and current entries. Editing keeps the manual save ID and original sheet; reopening keeps original suggestion evidence. Invalid/stale requests change nothing. The weekly 168-hour check uses the replacement contribution when editing.

`transaction.atomic()` wraps corrections, sends and decisions. The existing SQLite writer lock is obtained before action reads. Lock retries run the entire operation with fresh authorization/state checks. User messages expose no SQL paths or database exception text. A potentially uncertain result directs the user to check the current status before retrying. Templates escape reasons and history by default.

No frontend action grants permission by itself. Direct URLs, wrong employee/manager IDs, POSTed reviewer/total values, oversized IDs and stale cycle IDs are covered by developer tests.
