> **Note added later on 20 December 2026.** This review was written by another working session on the branch `fix/six-feature-independent-review`. It was saved as a file named `docs/audits` without an extension, which would block the folder of that name. It was moved here, and its text is unchanged below this note.
>
> It describes the state of the local working copy at that time, **before** the leave data was separated as a Sprint 2 change. So "migrations 0015 to 0017" and "510 tests" mean the combined copy. After the separation, the Sprint 1 branch has migrations 0015 and 0016 and 501 tests, and the Sprint 2 branch (`feature/pb07-leave-data`) adds migration 0017 and reaches 510 tests. Both loader fixes of this review are kept in the Sprint 1 branch. See [Regression test report](../Sprint-1-Review/Regression-Test-Report.md).
>
> The folder `docs/Sprint-1-Review/`, which this review found missing, now exists.

# Six-feature independent review (in progress)

Date: 20 December 2026. Scope: PB01, PB02, PB03, PB04, PB11 and PB12 only.

## Safety and starting point

- Started at `510cc09` with extensive pre-existing uncommitted application and documentation work. Created local branch `fix/six-feature-independent-review` without resetting or stashing it.
- PR #12 is an open draft for documentation reorganization (`docs/repo-cleanup`), plus one PB02 test path change. Keep this report separate from its moved documentation paths.
- The live `db.sqlite3` must not be migrated or edited. Django's test runner creates a separate test database.
- The `python` command resolves to a Windows Store alias. Use `.venv\\Scripts\\python.exe` for verification.

## Evidence and review log

| Area | Evidence checked | Result / open work |
| --- | --- | --- |
| Git and PR | Branches, recent commits, local status, PR #12 metadata and files | Existing local work preserved; PR #12 has 431 mostly documentation files. |
| Requirements | Current BA requirements for all six features; PB12 independent reassessment brief | BA and QA approvals remain pending in several documents; do not invent decisions. |
| Automated baseline | `.venv\\Scripts\\python.exe manage.py test --noinput` | 508 tests passed in 251.690 s; system check clean. |
| Browser workflows | Chrome DevTools against a fresh temporary database and profile | E01 loaded a week, confirmed 0.50 h, reviewed and sent it. M01 saw the sent week, collected PR001 activity, and could not open TS04 or M02's PR003. No horizontal overflow on the week and progress pages at 375 px; progress also checked at 1366 px. |
| Database and migrations | SQLite backup API copied the real database to a temporary file | Applied 0015–0017 to the copy; `check_records` found no differences in 11 timesheets and 4 projects; `integrity_check` was `ok`; `foreign_key_check` returned no rows. Real database SHA-256 stayed `56073e0745817c5962598fcce3b9ca5eeb018778ff15248a7f20e5ce69610ff0`. |
| Diagrams | Parsed 15 local Draw.io XML files | All parsed. PB01–PB03 diagrams are PDF only; PB11 Draw.io files are archived. Visual and semantic agreement of every diagram remains unverified. |

## Confirmed findings and corrections

1. **PB11 sample project ID collision (fixed).** A project with ID `PR001` was renamed to `Client Portal`, and its sample team and environments were removed. Before the fix, rerunning `load_demo_data` silently attached the Portal sample team and environments to this different project. The new regression test failed with `CommandError not raised`. `load_projects` now checks an existing sample project's name and manager before adding any sample children; the command's transaction rolls back on a mismatch. The targeted regression test passes. This is also relevant to PB12 because sample environments decide which activity can be collected.
2. **PB01 sample timesheet ID collision (fixed).** An existing `TS01` for E01 on 16 November was silently treated as the sample `TS01` for 30 November. The new regression test failed before correction. The loader now checks an existing sample sheet's owner and week, while leaving its saved hours and status alone. The targeted regression test passes.

The baseline did not independently establish a further application defect. Prior developer claims are not treated as independent evidence.

## Documentation and readiness limits

- The working tree does not contain `docs/Sprint-1-Review/` although the root README and story indexes link to its reports, traceability workbook, BA decisions and diagram discrepancies. PR #12 does not include this folder. The local product backlog workbook is also absent; PR #12 adds a Sprint 2 proposal and a sprint backlog, but it does not supply the original workbook. The six BA requirement files were available and compared with the code and tests. These missing sources prevent a complete independent backlog and document-link sign-off. This report is kept separate from PR #12's reorganized paths.
- BA and QA approval is still pending for several rules, according to the current requirements. PB12's 15-minute scheduled collection has no registered production task. Browser checks used Chrome on Windows with fresh demo data, not real accounts or devices.
- The local settings use `DEBUG=True`, a fixed development secret, and no allowed hosts. These are documented local-demo settings, not a verified production configuration.

## Final checks

- `check`: passed, zero issues.
- `makemigrations --check --dry-run`: passed, no changes detected.
- `migrate --check` on the real database: exit 1 because migrations 0015–0017 are unapplied. The real database was not migrated. All three migrations applied successfully to the temporary copy; `migrate --check` then passed on that copy.
- `git diff --check`: passed; Git only noted a line-ending conversion warning for `portal/templates/portal/recorded_work.html`.
- Full suite after both loader fixes: 510 tests passed in 189.229 s, zero failures. Baseline was 508 tests.
- Final live database SHA-256 remained `56073e0745817c5962598fcce3b9ca5eeb018778ff15248a7f20e5ce69610ff0`.

## Feature summary

| Feature | Requirements and integration evidence | Independent issue | Readiness limit |
| --- | --- | --- | --- |
| PB01 | Sign-in, roles, private timesheets, stored leave data and demo import covered by existing tests and the Chrome E01/M01 check. | Sample sheet ID collision fixed with regression test. | Original backlog and BA decisions unavailable; browser Back privacy across browsers unverified. |
| PB02 | Meeting and Jira suggestions, duplicate source keys, local week and capacity covered by tests; Chrome loaded an E01 week. | None confirmed. | Three BA choices remain open; source diagrams are PDF only. |
| PB03 | Confirm, edit, reject, manual entry, totals and ownership covered by tests; Chrome confirmed one 0.50 h suggestion. | None confirmed. | BA decisions D2–D4 and independent QA remain open. |
| PB04 | Review, send, lock, manager visibility and private drafts covered by tests and Chrome. | None confirmed. | Business policy exceptions remain open; PB05 approval is outside scope. |
| PB11 | Project create, assignment, environment, tasks, capacity and name reuse covered by tests; Chrome showed E01 projects. | Sample project ID collision fixed with regression test. | BA sign-off and current source diagrams remain open. |
| PB12 | Collection, progress, task and activity counts, source linking, privacy and duplicate prevention covered by tests and Chrome manager flow. | No new defect confirmed; PB11 loader correction prevents foreign sample environments. | 15-minute job is not registered; BA/QA review remains open. |

The 510-test result is for the portal as a whole; feature test counts were not separated. The integration test `WholeWorkflowTests` exercises PB11 setup, PB12 collection, PB02 suggestions, PB03 decisions and PB04 submission with PB01 access rules. It passed as part of the suite.
