# How PB04 fits the application

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

## Request lifecycle

1. `portal/urls.py` routes `/employee/my-timesheet/<reference>/send/` to `send_for_review` in `portal/views.py`. GET obtains an owned draft and renders its review within a transaction.
2. `portal/submission.py` calls `week_summary` for day rows and `hours_breakdown` for exact amounts. It signs identities, dates, work, schedule and warnings. `send_week.html` shows the recipient and only offers the form when eligible.
3. POST repeats the ownership checks, recalculates and checks the version. `lock_week` conditionally changes one row. `record_submission` inserts its event in the same transaction. SQLite guards reject inconsistent writes.
4. The response redirects to the normal week. `my_timesheet.html` no longer offers draft actions. `sent_time.html` displays local time. Manager dashboards use the existing direct-report filter. `timesheet_detail.html` shows the latest event when present.
5. `portal/admin.py` keeps the breakdown view-only. The staff page includes the sender and amount. `check_records` independently flags damaged relationships.

## Files and dependencies

The app uses existing Django, SQLite, templates, CSS and the standard library. There is no new runtime package. Browser automation and office-document tools were external verification aids. The CSS in `portal/static/portal/portal.css` changes compact navigation without a new JavaScript handler.

[Sequence](../Diagrams/Sprint-1-SD-PB-04-Submit-timesheet-v2.png) · [Activity](../Diagrams/Sprint-1-AD-PB-04-Submit-timesheet-v2.png) · [Storage](../02-Design/Database-Design.md) · [Implementation](Implementation-Notes.md)
