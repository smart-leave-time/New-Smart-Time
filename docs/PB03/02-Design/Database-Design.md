# Database design and migration

Each employee profile belongs to a Django account and one manager. A manager also has one account. Earlier triggers prevent one account from taking both portal roles. A weekly sheet belongs to one employee. There can be many suggestions and manual entries for that sheet.

```text
User 1 -- 0..1 ManagerProfile 1 -- many EmployeeProfile 0..1 -- 1 User
EmployeeProfile 1 -- many CalendarMeeting / JiraTaskActivity / EmployeeWorkingHours
EmployeeProfile 1 -- many Timesheet
Timesheet 1 -- many TimesheetSuggestion
Timesheet 1 -- many ManualTimesheetEntry
```

A suggestion uses the employee, source type, reference and date to identify a matching activity. Two external tables make a single ordinary source foreign key insufficient. The manual table needs only the parent and date. A separate employee column could disagree with the parent.

## Migration path

- 0001 and 0002 supply account relationships, sheets and integrity guards. 0003 and 0004 supply PB-02 sources, schedules, suggestion rows and source guards.
- Stage 02 added `0005_pb03_storage`. It creates the manual table, changes the decision constraint, copies old totals once using a field expression, restores nine dependent triggers and adds nine more. Four profile guards remain. There are 22 in this database.
- The existing Stage 02 report records a pre-migration SQLite backup outside Git and an upgrade rehearsal. No new migration was needed or applied for the remaining work. Old data matched the baseline fingerprint.

For recovery, stop application writes and preserve the current file separately. Verify the backup integrity, foreign keys, version and record totals on an isolated copy. Keep later work available for reconciliation. The pre-0005 backup cannot contain new decisions. Reverse migration is refused when it would lose manual rows, decisions or changed totals. Never force a reversal to clear a warning.
