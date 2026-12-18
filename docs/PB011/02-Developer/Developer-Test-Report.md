# Developer test report

**Smart Time and Leave Assistance** · PB011 · Project setup, work environments and assignment

Review owner — Developer / Sanjay · v1.0 · 17 December 2026 · AI draft pending role review

> 229 Django tests passed, including 51 PB-11 tests and 178 earlier tests. Zero failures, errors or skips. Chrome produced five passing observations and three findings. All 48 independent manual cases are Not Run.

## Environment and isolation

Windows 11 build 26300, Python 3.14.6 (64-bit), Django 6.0.11 and SQLite 3.50.4. Branch main at 1fe2e22. Commands used the repository .venv interpreter from the project root.

17 December 2026, 09:38:48–09:40:04 +05:30. The suite created and destroyed file:memorydb_default?mode=memory&cache=shared. The other checks inspected the configured schema and migration status. The original database SHA-256 matched before and after.

| Command | Expected | Actual | Exit |
| --- | --- | --- | --- |
| python manage.py check | No system issues | No issues, 0 silenced | 0 |
| python manage.py makemigrations --check --dry-run | No migration changes | No changes detected | 0 |
| python manage.py migrate --check | All migrations applied | Silent success | 0 |
| python manage.py showmigrations | Applied markers through portal 0006 | 24 applied including portal.0006_pb11_projects | 0 |
| python manage.py test --verbosity 2 | All discovered tests pass | 229 tests in 62.510 s, OK | 0 |

## Results by area

| Suite | Passed | Assertions exercised |
| --- | --- | --- |
| test_pb11_models | 16 | Seed repeatability, admin, keys, hours, guards and capacity. |
| test_pb11_access | 11 | Role, ownership, unknown ID, sign-in, POST, CSRF and navigation. |
| test_pb11_views | 24 | Forms, list, messages, completed state, import and employee view. |
| Earlier portal tests | 178 | Identity, access, data, suggestions, decisions and manual entries. |

The first launcher attempt resolved a Python installation without Django. Those five invocations stopped at import. The recorded successful rerun used .venv explicitly. An initial browser harness also stopped on a synchronous ORM call in the browser loop. The fresh run read the sandbox results through SQLite instead.

## Browser observations and remaining issues

Playwright drove installed Chrome 159.0.8154.59 against a local Django WSGI server with a newly migrated disposable database. Only synthetic accounts were used. The loader created 16 feature rows then zero. load_pb02_data added 12 meetings, 11 Jira activities and 21 schedule rows.

| ID | Focus | Actual result | Outcome |
| --- | --- | --- | --- |
| B01 | Portfolio and counts | M01 opened Projects. Owned codes included PR001 and PR004. PR003 was absent. | Pass |
| B02 | Import distinct keys | The first import made seven tasks including JT05. The second kept seven and showed the no-new-tasks message. | Pass |
| B03 | Exceed capacity | The assignment persisted. Team displayed 32.00 h and an Over capacity badge. | Pass |
| B04 | Personal view | At 375 px E01 saw PR001, PR004 and JT01. PR002 was absent. Page overflow measured 0 px. | Pass |
| B05 | Case duplicate | PORTAL produced the duplicate message on the new project form. | Pass |
| B06 | Accented case duplicate | Case-insensitive uniqueness fails for Café and CAFÉ. Both saved as PR005 and PR006. | Fail |
| B07 | Completed empty instructions | Completed PR004 with no tasks invites the manager to add or load tasks although both actions are unavailable. | Fail |
| B08 | Warning position | The save redirects to #team. At 1366 × 850 the warning starts 385 px above the viewport. The Team badge remains visible. | Fail |

## Coverage gaps

A passing response-content assertion does not locate a message on screen. Verify focus, keyboard use, narrow forms, link behaviour, cold sessions, non-ASCII comparisons and simultaneous writes independently. The three findings need triage. No code fix or post-fix retest is claimed.

The full method list is in ../03-QA/Test-Execution-Report.xlsx. Browser images and console excerpts are in ../03-QA/Test-Evidence.pdf. Historical timing in docs/PB11 belongs to an earlier run.
