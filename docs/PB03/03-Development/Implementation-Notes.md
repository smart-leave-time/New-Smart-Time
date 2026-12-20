# Implementation notes

| File in portal | What to inspect |
| --- | --- |
| models.py | Original and final fields, status choices, opening balance and manual validation. |
| migrations/0005_pb03_storage.py | Data copy, SQLite guards and safe reversal check. Keep old migrations unchanged. |
| forms.py | EntryForm builds choices from two employee-filtered feeds. ManualEntryForm adds the local date and UUID. |
| urls.py | Separate decision and manual routes pass a reference and optional numeric row key. |
| views.py | my_timesheet handles the picker. week_page prepares shared output. draft_context builds editors. record_work checks role, handles POST, retry and response. |
| entries.py | source_version fingerprints the displayed source. decide and add_manual return a bound invalid form or a message. save_entry wraps the write and total. |
| suggestions.py | Existing generation stays intact. week_summary partitions rows and sums recorded amounts by date. |
| templates/portal | workspace keeps navigation active. my_timesheet includes recorded_work and entry_form. suggestions provides row actions. |
| static/portal | portal.css aligns the existing table and stacked cards. portal.js blocks a repeated submission without disabling the clicked button. |
| test_pb03_*.py | Data, decisions, manual work, UI and concurrent workflows. |

## Maintenance

Use `python manage.py test portal.test_pb03_workflow` to reproduce the two-connection checks, then run the full suite. A successful redirect alone is weak evidence. Inspect row counts and amounts as the tests do. During a lock, retry outside the failed transaction. Avoid saving an entry from a view that skips the common calculation. Model-only saves do not update totals automatically.
