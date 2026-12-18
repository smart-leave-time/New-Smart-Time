# PB04 data dictionary

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

All PB04 event and compatibility fields, plus the existing fields used by this workflow. Table names use the portal_ prefix and lowercase model name.

| Model | Field | Type | Meaning and constraint |
| --- | --- | --- | --- |
| Timesheet | id | BigAutoField | Internal PK. Foreign keys target this value. |
| Timesheet | timesheet_id | CharField 32 | Unique public URL reference. |
| Timesheet | employee_id | Required FK | EmployeeProfile, PROTECT. Different from a profile’s public code. |
| Timesheet | week_start | DateField | Monday. Unique with employee. |
| Timesheet | total_hours | Decimal 5,2 | Required 0–168. One reconciled weekly amount. |
| Timesheet | opening_hours | Decimal 5,2 | Default zero. Initial total preserved on creation and immutable later. |
| Timesheet | status | CharField 16 | draft by default, pending_review, approved or rejected. |
| Timesheet | created_at / updated_at | DateTimeField | Creation and latest update. Conditional submission sets updated_at explicitly. |
| TimesheetSubmission | id | BigAutoField | PK for a single event. |
| TimesheetSubmission | timesheet_id | Required FK | Numeric Timesheet PK. PROTECT. Related name submissions. |
| TimesheetSubmission | submitted_by_id | Required FK | Submitting auth user. PROTECT. Must equal employee.user_id. |
| TimesheetSubmission | submitted_at | DateTimeField | Explicit timestamp. UTC persisted. Render Asia/Colombo. Must match updated_at on the pending transition. |
| TimesheetSubmission | total_hours | Decimal 5,2 | Base range 0–168, two decimal places. Insert requires a positive value and matching components. |
| LegacyPendingSheet | timesheet_id | OneToOneField | Required PK and FK with CASCADE. Imported pending week with no submission event. |
| TimesheetSuggestion | confirmation_status | CharField 16 | unconfirmed, confirmed or rejected. Only confirmed counts. |
| TimesheetSuggestion | final_hours / final_project_name | Decimal 5,2 / text | Count final amount and display the chosen project. Keep source amount separate. |
| ManualTimesheetEntry | activity_date / project_name / hours | Date / text / decimal 5,2 | Work on a day in the draft. Each saved manual amount counts. |
| ManualTimesheetEntry | save_id | UUIDField | Unique per sheet for one PB03 save intent. |
| EmployeeWorkingHours | weekday / working_hours | Small integer / decimal 4,2 | Monday 0 through Sunday 6. Daily capacity in hours, 0–24. |
| EmployeeProfile | user_id / manager_id | One to one / required FK | Links a login and current manager. The latter drives routing. |
