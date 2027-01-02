# Overall development review of Sprint 1

> **Manual QA update · 22 December 2026**  
> Nusaiba (QA) manually tested all 158 Sprint 1 cases across seven features. **157 passed and 1 failed.** See the [team summary](../README.md#manual-qa). The original review below records the status at the time of review. Formal sign-off remains separate.

Sprint 1 review · 20 December 2026 · stories PB01 to PB04, PB11 and PB12

Written for the team: the BA, the Developer, QA and the Scrum Master. It is the developer's review and is not a QA sign-off or a BA approval.

> **Note, 21 December 2026:** this review was written before PB05 was completed. PB05 is now built and in `main`. See the [feature overview](../README.md#the-features) for the current version.

## 1. Summary

| Question | Answer |
| --- | --- |
| Does Sprint 1 work as described? | Yes, with the corrections of this review. 85 acceptance criteria were checked one by one against the code and the tests (`Requirements-Traceability.xlsx`): on 20 December 2026, 80 were fully met and 5 depended on a BA decision. The BA decided or accepted those points on 2 January 2027 |
| What did the review find? | Seven defects in the existing code (section 3). None is known to have lost data in normal use. All are corrected on the branch `fix/sprint1-corrections`, each with tests that fail on the old code |
| Did the project keep its rules? | Yes. Every rule is still checked in the form, in the model and in the database, and no check was removed (18 rules were removed one at a time to prove that the tests notice, see `Regression-Test-Report.md`) |
| What is not finished? | All Sprint 1 stories are built, including PB05. The BA decisions of 2 January 2027 are in `Remaining-BA-Decisions.md`, together with the questions that are still open |
| What moved to Sprint 2? | Job type, leave balance, leave rules and holidays (backlog criterion of PB-01). The work is kept on `feature/pb07-leave-data` until the BA and the Product Owner decide |
| Is the database safe to update? | The two new migrations, 0015 and 0016, were run on copies of the real database: all 262 old rows unchanged, and going back to 0014 restores the old state exactly. The real database was not touched |

## 2. State of every story

| Story | In the code | Criteria checked | Open |
| --- | --- | --- | --- |
| PB01 Sign-in and accounts | Complete. Sign-in, roles, own-record access, dashboards, view-only admin | Fully met, except the leave data criterion (Sprint 2) | S1 to S4 |
| PB02 Timesheet suggestions | Complete. Meetings and Jira work become suggestions with warnings | Fully met | Five rules the BA has not ticked (P2-1 to P2-5), built as proposed |
| PB03 Edit and add hours | Complete. Confirm, edit, reject, manual hours, recorded total | Fully met | None, decided 2 January 2027 |
| PB04 Submit timesheet | Complete. Check, send, lock, history, manager's pending list | Fully met | None, decided 2 January 2027 |
| PB11 Project setup and assignments | Complete, with a stricter rule for inactive members | The other criteria are met. AC3, AC4 and AC10 keep their approved wording; the code follows a stricter reading (D1 to D3). The BA decided these points on 2 January 2027 | None, decided 2 January 2027 |
| PB12 Project progress | Complete, with fixed linked IDs. Task completion (D-04) is not built | AC03 (Delayed): the BA decided this on 2 January 2027 | None, decided 2 January 2027 |
| PB05 Approve or return | Built after this review, now in `main` | 25 of 25 test cases passed | None |

The backlog has 27 criteria. 16 are fully met, 8 are outside the sprint scope, 1 is only partly met (PB-01 leave data), 1 is a documentation mismatch (PB-05), and 1 depended on the BA (PB-12 Delayed). The BA decided that point on 2 January 2027.

## 3. Defects found and corrected

| # | Defect | Severity | Corrected in |
| --- | --- | --- | --- |
| 1 | An inactive team member could be given a new task. The employee cannot open the project, so nobody would see the task | Medium | Commit 4, migration 0015 |
| 2 | A reused project name could bring another project's Jira tasks into a project when the Jira row had no project ID | Medium | Commit 5 |
| 3 | `INSERT OR REPLACE` could skip the delete rules, and the IDs of linked records (meeting, Jira work, environment) could be changed. A probe lost 25 rows before the fix and 0 after | Medium | Commit 6, migration 0016, `recursive_triggers` |
| 4 | Two loaders could attach sample IDs to other data (the PB11 sample project ID, and timesheet TS01 of another owner). Found by the independent session | Medium, Low | Commit 7 |
| 5 | Refused entry actions showed Django's plain 403 page instead of the portal's own "Access denied." page | Low | Commit 2 |
| 6 | Created and last updated dates on a timesheet page showed UTC, not Sri Lanka time | Low | Commit 3 |
| 7 | Opening hours were not explained to the user, and rules of PB03 were missing a test | Low | Commit 8 |

Two other items are changes of scope, not defects: the leave data (section 1) and the diagram problems (`Diagram-Discrepancies.md`).

## 4. Quality of the work

| Area | Judgment |
| --- | --- |
| Design | One app, plain Django, three layers of rules. A student can follow it. See `Code-Quality-Review.md` |
| Tests | 476 tests before, 506 after. All pass. 17 of the first 25 new tests fail on the old code (15 review tests and the 2 loader tests). The others protect rules that already worked, or were added after the review of pull request 14 |
| Database | Triggers and constraints protect data even outside the portal. The cost is complex migrations |
| Documents | Complete, but they had drifted from the code. They now agree on every point that was checked (`Documentation-Consistency.md`) |
| Process | Every story has requirements, design, tests and notes. No QA or BA sign-off exists for PB11 and PB12 |

## 5. Risks

| Risk | Effect | What to do |
| --- | --- | --- |
| The leave data scope is not decided | The Sprint 2 branch cannot be merged | Ask the BA and the Product Owner (S1 to S4) |
| No QA sign-off exists | The sprint cannot be called accepted | QA records the failed case and reviews the results for sign-off |
| Study materials leave the repository with PR #13 | They exist only in the archive outside the repository | Keep the archive (see `File-Cleanup-Report.md`) |
| PB05 needs a second submission event per week | Migration 0008 allows one | PB05 needs its own migration and BA answers P5-1 to P5-4 |
| The 15-minute collection is a command, not a scheduled task | Nothing collects automatically | Decide and approve before registering one |
| The local `main` is behind `origin/main` | A wrong branch could be used as a base | Create new branches from the merged remote `main` |

## 6. PB05

PB05 is built and is in `main` (pull request 18, merged on 20 December 2026). It added the decision events, the return of a week with a reason and the correction cycle. The BA decided the four PB05 questions on 2 January 2027, see `Remaining-BA-Decisions.md`.
