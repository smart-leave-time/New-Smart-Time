# PB05 implementation notes

## Design decisions

Reuse the rejected value, submission primary key, PB03 forms/calculations, PB04 summary signing, existing role/visibility functions and PB11 SQLite writer lock. A separate review row is simpler than mutating submission records; a separate snapshot table preserves old event rows and avoids a SQLite rebuild.

SQLite's AFTER INSERT triggers make snapshot/event and review/status changes indivisible, including direct bulk writes. The before-write guards still reject mismatched owners, sources, totals, timestamps and historical replacement. The new migration imports frozen guard definitions from historical migrations only to restore them on a safe reversal; application code does not import migrations.

## Files and integration

See the technical overview and data dictionary for application files. `test_pb05_workflow.py`, `test_pb05_concurrency.py` and `test_pb05_migrations.py` add meaningful workflow, direct-database, real-race and migration verification. Browser and copy-verification scripts under Testing use isolated files.

Older tests deliberately manufactured statuses without submission evidence. PB05 now protects those transitions. A test-only `set_fixture_status` helper briefly suspends/restores only the new import-state guard to build those historical fixtures; it is never called by application code. Assertions remain in place. Existing tests also adopt the selected Needs correction wording and authorized aggregate, restore snapshot guards during race cleanup, and pin the 0015/0016 migration assertion to its actual endpoint. Damaged-import diagnostics explicitly bypass snapshot creation only inside their rolled-back fixture.

## Findings corrected during development

- Added missing dashboard message rendering so decision success/errors remain visible after redirects.
- Kept the manual delete guard compatible with deferred foreign-key deletion order while still blocking locked parents.
- Updated migration test fixtures to apply the current auth schema and adapt raw UTC timestamps correctly.
- Closed an inherited status-import gap: direct Draft→Approved and changes to imported locked records now fail; imported approved rows cannot be removed/replaced.

Supporting tools for workbooks, PDF generation and browser DevTools are installed only outside the repository. `requirements.txt` and application dependencies are unchanged.
