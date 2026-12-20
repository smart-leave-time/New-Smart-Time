# PB12 development progress

Collect work activities and monitor project progress · Jira MPMT-57 · branch `feature/pb12-activity-monitoring`

Last updated: 19 December 2026

> **Update of 20 December 2026.** This report describes 19 December 2026. Since then PB12 was merged into `main` with pull request 10 (19 December, 22:40), M01 collected project PR002 twice in the real database (4 new records, then none), and R04, R05 and R10 were corrected in the Sprint 1 review. See the [Implementation notes](Implementation-Notes.md), section 10.

## Where we are

| Item | State |
| --- | --- |
| Current point | Findings R03 and R06 to R09 of the last review fixed, documents corrected, branch pushed. 476 tests passed. Manual QA and decisions open |
| Finished | Stages 00 to 18 |
| Started | Stage 19, GitHub delivery. The branch is pushed. Pull request and merge need approval |
| Application code | Committed. Migrations 0011 to 0014 |
| Database on Sanjay's computer | At 0014 since 19 December 2026, 20:08. 23 missing project IDs added at 22:03 after a new backup |
| Activity in that database | Nothing collected yet |
| Git | 20 commits on the feature branch. See [Git version history](Git-Version-History.md) |
| Jira | Not changed |

PB12 is **not completely done**. Manual QA, BA confirmation, an independent review of the current version, the pull request, the merge and the schedule are open.

## Stages

| Stage | Result | Status |
| --- | --- | --- |
| 00 Project and Git check | Base `2ea1c87`, 346 tests passed, database intact | Done |
| 01 Business analysis | 17 functional and 6 non-functional requirements | Done, BA review open |
| 02 Rules and calculations | 26 business rules | Done, BA review open |
| 03 Sample data | 46 records with expected results | Done |
| 04 Diagrams and wireframes | 5 drawings with 13 sheets | Done. Not opened in draw.io yet |
| 05 Technical design | Design changed after Checkpoint 01 | Done |
| **Checkpoint 01** | Workflow, D-02, D-03 and D-05 approved on 19 December 2026. D-04 not approved | Passed |
| 06 Database | Migration 0011 with 2 tables and 6 triggers. Rehearsed on a copy first | Done |
| 07 Collection | `activities.py`, `pb12_data.json`, the command | Done |
| 08 Calculations | `progress.py` | Done |
| 09 Access and views | Two addresses, only for the project's manager | Done |
| 10 Page | `project_progress.html`, one new button on the project page | Done |
| 11 Connection with other stories | Suggestions, drafts and submission unchanged | Done |
| 12 Automated tests | 83 new tests, 29 more after the review, and 1 for N03. 3 more for PB11 | Done |
| 13 Regression | All 346 existing tests pass | Done |
| 14 Browser checks | 40 of 40 passed in Chrome | Done |
| 15 Role documents | Four role folders, in Markdown, PDF, Excel and draw.io | Done, team review open |
| 16 Study guide | 27 chapters, 38 viva questions | Done |
| 17 Final verification | [Report](../04-Testing/Final-Verification-Report.md) with the workflow check | Done |
| 18 Local commits | See [Git version history](Git-Version-History.md) | Done |
| **Checkpoint 02** | Sanjay asked for an independent review. Result: not ready, 13 findings | Passed back for corrections |
| Corrections | F01 to F04, F06, F08, F09 and F13 fixed with tests. D01 to D29 corrected. 449 tests pass | Approved by Sanjay on 19 December 2026 |
| Before the real database | F10 and F11 fixed with migration 0013. The sample loader no longer guesses. Both migrations and the loader checked on fresh copies. PB11 risk investigated. 458 tests pass | Done. The change to the real database is **waiting for approval** |
| Decisions of 19 December 2026 | A re-check by the same AI tool found N01 to N03. Sanjay decided: N01 and N02 are known limitations, N03 and Load Jira tasks of PB11 are corrected. 462 tests pass | Done |
| Final developer review | F01–F13, N01–N03, PB11 isolation, workflow and migration rehearsal | 471 tests passed. Independent acceptance pending |
| Product Backlog.xlsx | Checked all three D8 criteria and added the missing project warning | D-12 awaits BA confirmation. Two new tests passed |
| Review of `fcc0d4e` | 13 points, R01 to R13. Made by the tool that wrote most of PB12, so not independent | Sanjay decided on 19 December 2026 |
| Corrections after it | R03 and R06 to R09 fixed, five new tests. R04, R05 and R10 documented as known limitations. Documents corrected (R11, R12). Real database completed (R02) | Done. 476 tests passed |
| 19 GitHub delivery | Branch pushed on Sanjay's instruction | Pull request, merge and Jira **open** |

## What changed after Checkpoint 01

| Before | Now | Reason |
| --- | --- | --- |
| Meetings and Jira work were copied into a new file | Only links to the existing PB02 records | One source for each piece of data |
| Collection by command or button | The scheduled command is available. Registration is pending | D-02 |
| No record of collections | Save successes and failed attempts when the database is writable | The page must show the last collection time |
| One table and 4 triggers | Two tables and 13 PB12 triggers through 0014 | The two changes above |

## Problems found during development

| ID | Problem | Severity | State |
| --- | --- | --- | --- |
| CR-01 | A completed project showed an old failure warning forever | Low | Fixed |
| CR-02 | The failure warning touched the next line on the page | Low | Fixed |
| CR-03 | The upgrade test would have failed as soon as a later story added a migration | Medium | Fixed |
| Loader | The sample loader gave project IDs without looking at the projects of the database | Medium | Fixed |
| PB11 | Load Jira tasks found tasks only by project name, so a reused name could load the wrong tasks | Medium | Fixed |
| N01 | SQLite could replace linked history | Medium | `INSERT OR REPLACE` is blocked by 0014. See R04 |
| N02 | NULs, invalid dates and file activity source fields | Low | Corrected in 0014 and sample validation |
| N03 | The message after a project rename was out of date | Low | Fixed |
| CR-04 | The portal has no `favicon.ico`. It had none before PB12 | Low | Not changed |
| R03 | A copy of the database was not ignored by Git | Medium | Fixed |
| R04, R05 | Two commands typed directly into the database file get around the protection of history | Low | Known limitation |
| R06 | One unusable project name in a PB02 record stopped the whole collection | Low | Fixed |
| R07 | Delayed was shown only on the progress page | Low | Fixed |
| R08 | The page did not say where tasks come from | Low | Fixed |
| R09 | Wrong message when the project was completed during the request | Low | Fixed |
| R10 | Seven rules have no test of their own | Low | Known limitation |

The details, and the 13 findings of the independent review, are in the [Implementation notes](Implementation-Notes.md).

## What remains

| Who | What |
| --- | --- |
| Sanjay | Decide about the pull request, the merge, the first collection in the real database and the schedule |
| Warun | Decide D-04. Confirm D-01 and D-06 to D-12. For D-12: AC03 says "items", only the whole project is flagged (R01) |
| Nusaiba | 26 manual checks and the sign-off |
| Miyashi | Definition of Done, Jira MPMT-57 |
| Another person or tool | Independent review of the current version |
