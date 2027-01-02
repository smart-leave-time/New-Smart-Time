# Remaining decisions for the Business Analyst and the Product Owner

Sprint 1 review · 20 December 2026 · Updated 2 January 2027

These questions cannot be answered from the code or from the approved documents. The developer did not guess. For each one the portal does something safe, and the table says what that is.

Warun, the Business Analyst (BA), decided many of these questions on 2 January 2027. See the decision record below. A row that is not marked as decided or accepted is still open.

> **Note, 21 December 2026:** PB05 is now built and in `main`. The page shows **Needs correction**. A returned week can be corrected and sent again as often as needed: decisions can be reopened, and manual entries changed or removed. The BA decided these points on 2 January 2027.

## Decision record, 2 January 2027

Decisions of Warun, Business Analyst.

| # | Story | Decision |
| --- | --- | --- |
| 1 | PB03 | At most 24 recorded hours a day and 168 a week. Extra hours above the schedule give a warning |
| 2 | PB04 | A week can be sent before it ends |
| 3 | PB05 | A returned week has the status **Needs correction**. The employee can correct and resubmit it, with no limit on attempts |
| 4 | PB05 | The employee's current manager approves, also for weeks already waiting |
| 5 | PB11 | Inactive members get no new tasks. Existing tasks and history stay |
| 6 | PB11 | Jira tasks load only when the project ID and name both match |
| 7 | PB12 | **Delayed** means the end date has passed and the status is not Completed |
| 8 | PB12 | The manager collects activity with a button. No automatic schedule in the MVP |
| 9 | PB12 | The manager chooses a task's status when creating it. The progress page does not change it. Condition: another way to update it must exist. It does: the Django admin site |

The BA also wrote that the requirements for PB-03, PB-04, PB-05, PB-11 and PB-12 are acceptable for the MVP.

About decision 9: the Django admin site is for staff accounts. A task of a completed project is read-only there.

## BA concerns, 2 January 2027

| Story | Concern | What was done |
| --- | --- | --- |
| PB-03 | A weekly limit alone allows more than 24 hours in a day | The portal now refuses this |
| PB-11 | A Jira project rename can stop tasks loading | The matching rule stays, and Load Jira tasks now warns about a mismatch |
| PB-12 | Task status must be updatable somewhere | Jira does not update an existing task in the MVP. Staff can change it in the Django admin site, except on a completed project. Accepted by the BA on 2 January 2027 |

## 1. Scope decision: leave data

| # | Question | What the portal does today | Who decides |
| --- | --- | --- | --- |
| S1 | The old backlog lists "Stores job type, leave balance, daily hours, leave rules and holidays" under PB-01. The revised backlog proposal moves the leave-specific data to PB-07 in Sprint 2. Which one is final? | Sprint 1 stores **daily working hours** only (PB-02 needs them). Job type, leave balance, leave rules and holidays are kept on the branch `feature/pb07-leave-data` and are **not** in the Sprint 1 baseline | **Decided 2 January 2027** by Warun (BA): this data belongs to PB-07 in Sprint 2, not PB-01 |
| S2 | Which sample set is right for the leave data? The workbook in the repository (`PB02-Sample-Data.xlsx`) marks the rules "Demo only, to confirm" and has no balances. A newer BA pack has balances 12, 5 and 7, a Friday of 6 hours for E02 and holidays on 8 and 15 December, marked "Illustrative values only" | The Sprint 2 branch uses the workbook in the repository and saves every rule and holiday as "not confirmed". The repository workbook is used for the Sprint 1 demonstration (P2-5) | BA. Sprint 2, with PB-07, not decided |
| S3 | Do leave rules and holidays ever become company policy, and who may edit them? | They are view-only in the admin site. No screen edits them (HR screens are "Not in MVP") | BA, Product Owner. Sprint 2, with PB-07, not decided |
| S4 | Do managers also have a job type and a leave balance? Should an employee see their balance before PB-07? | Only employees have these fields. Nobody sees the balance in the portal | BA. Sprint 2, with PB-07, not decided |

## 2. PB02 (decided by Warun, 2 January 2027)

| # | Question | What the portal does today | BA decision |
| --- | --- | --- | --- |
| P2-1 | Keep active Jira tasks that have no worklog visible, with blank hours? | Built as proposed: the row is shown with blank hours and says **Hours required** | Accepted for the MVP, 2 January 2027 |
| P2-2 | Overlapping meetings: mark both and leave both hours blank? Meetings that only touch do not overlap | Built as proposed | Accepted for the MVP, 2 January 2027 |
| P2-3 | Compare known hours with the schedule of the weekday and warn only above capacity? Never cut or pad hours | Built as proposed | Accepted for the MVP, 2 January 2027 |
| P2-4 | The proposal says "flag invalid intervals". A meeting that ends before it starts cannot be saved at all, so there is nothing to flag. Is that acceptable? | Such a meeting is refused when it is saved | Accepted for the MVP, 2 January 2027 |
| P2-5 | Which sample data set is final for the demonstration? (also S2 above) | The workbook in the repository | Accepted for the MVP, 2 January 2027 |

## 3. PB03

| # | Question | What the portal does today | BA decision |
| --- | --- | --- | --- |
| D2 | A daily or per-entry limit for hours | At most 24 recorded hours a day and 168 a week. Hours above the schedule give a warning | **Decided 2 January 2027** (decision 1) |
| D3 | May an employee reopen a decision or change or remove a manual entry? | Returned weeks can be corrected: decisions can be reopened, and manual entries changed or removed. Draft weeks have no reopening | **Decided 2 January 2027**: returned weeks can be corrected (decision 3). No reopening of Draft weeks is accepted for the MVP as built |
| D4 | Duplicate manual entries | A save ID stops a repeated submit of the same form. A second entry saved on purpose is allowed | Accepted for the MVP as built, 2 January 2027 |
| D5 | Where do the project choices come from, and should entries store a project ID? | Choices come from the employee's own Calendar and Jira names. Entries store the project name as text, so an old entry keeps the old name after a rename | Accepted for the MVP as built, 2 January 2027 |
| D7 | The opening hours of the sample weeks TS01 to TS04 (6, 4, 7 and 2 hours) | They are kept and counted once. A new week never starts with opening hours | Accepted for the MVP as built, 2 January 2027 |

## 4. PB04

| # | Question | What the portal does today | BA decision |
| --- | --- | --- | --- |
| P4-1 | Missing working schedules | Warn, and allow otherwise valid work. Name the missing weekdays that have activity | Accepted for the MVP as built, 2 January 2027 |
| P4-2 | Sending before Sunday, or sending a future week | A positive, consistent draft can be sent. There is no cutoff rule | **Decided 2 January 2027**: a week can be sent before it ends (decision 2) |
| P4-3 | The manager of an employee changes after sending (M13) | The pending list follows the current reporting line. The history stores sender, time and total | **Decided 2 January 2027**: the current manager approves (decision 4) |
| P4-4 | Exceptions for historical weeks | Legacy weeks get no invented event. Differences are reported by `check_records`. There is no override or repair | Accepted for the MVP as built, 2 January 2027 |

## 5. PB11

| # | Question | What the portal does today | BA decision |
| --- | --- | --- | --- |
| P11-1 | AC3, AC4 and AC10: the approved wording is unchanged, but the code follows a stricter reading. See the three decisions below. Option A of each is built | See D1, D2 and D3 | **Decided 2 January 2027** (decisions 5 and 6) |
| P11-2 | The environment "reference" in the BA diagram | Not stored | Accepted for the MVP as built, 2 January 2027 |
| P11-3 | May an employee whose account is deactivated still be assigned to a project? | They are offered for the team | Accepted for the MVP as built, 2 January 2027 |
| P11-4 | After a rename, should matching use the project ID alone? | ID and name must both match | **Decided 2 January 2027**: ID and name must both match (decision 6) |

### The three PB11 decisions (D1 to D3)

The approved wording of AC3, AC4 and AC10 was **not** changed in the documents. The code of pull request 14 follows the stricter reading in the options marked "built". The developer recommended the first option each time.

**Decided 2 January 2027.** The BA chose what is built: option A of D1 and D2 (decision 5) and option A of D3 (decision 6).

**Decision record, 20 December 2026.** The developer confirmed option A of D1, D2 and D3 as the team's provisional technical implementation decision, so that the Sprint 1 code could be merged. That record was **not** a BA approval. The BA's decision followed on 2 January 2027. The approved wording of AC3, AC4 and AC10 is unchanged.

**D1 · AC3: can an inactive member receive a new task?**
Approved: "Assignments can be marked inactive."

| Option | Effect |
| --- | --- |
| **A. No (recommended, built)** | An inactive member is not offered in the task form, and the form, the model and the database refuse the task. Tasks they already have stay and can be updated |
| B. Yes | The old behaviour. A manager can give a task to somebody who cannot open the project, so nobody sees it |

**D2 · AC4: does an inactive assignment count as "on the project team", and what happens to open tasks when a member becomes inactive?**
Approved: "The assignee must be on the project team."

| Option | Effect |
| --- | --- |
| **A. Active members only; old tasks keep their assignee (recommended, built)** | The manager sees the task and can reassign it |
| B. Inactive members count as on the team | Same as D1 option B |
| C. Open tasks are unassigned when the member becomes inactive | Needs new code and a rule for the history of the task |

**D3 · AC10: may Load Jira tasks use Jira work that has no project ID?**
Approved: the Jira `project_name` matches the project name, ignoring case; a recorded project ID must also agree; older name-only rows pass additional ownership checks.

| Option | Effect |
| --- | --- |
| **A. The project ID and the name must both match; work without an ID is not loaded (recommended, built)** | A project name that is used again after a rename cannot take over another project's private work. The work stays in the database and is used as soon as it has an ID. After a rename the Jira name must be updated too (P11-4) |
| B. Keep the name-only fallback with the ownership checks | The older behaviour. It needed about 30 lines of guesses (sample file, manager, old teams), and still depended on the order in which the sample data was loaded |
| C. The project ID alone | Survives a rename. The name is no longer a check |

Tests: `UnidentifiedJiraWorkTests` and `JiraWorkOfAnotherProjectTests` (a name used again, and work with the ID of another project) fail when the ID check is removed.

## 6. PB12

| # | Question | What the portal does today | BA decision |
| --- | --- | --- | --- |
| D-01 | Where does activity come from? | Meetings and Jira work come from the PB02 tables through links. Commits and test runs come from the file `pb12_data.json` | Accepted for the MVP as built, 2 January 2027 |
| D-04 | How does a task become Done? | The manager chooses the status when creating a task. The progress page does not change it. Staff can change it in the Django admin site, except on a completed project | **Decided 2 January 2027** (decision 9) |
| D-06 to D-11 | Rounding (one decimal, half up) and the other items of section 22 of the requirements | Built as proposed | Accepted for the MVP as built, 2 January 2027 |
| D-12, R01 | What does "overdue items" mean: projects, or tasks? Tasks have no due date | A project is **Delayed** when its end date has passed in Sri Lanka and it is not Completed | **Decided 2 January 2027** (decision 7) |
| P12-1 | An upper limit for a test count | 1,000,000 | Accepted for the MVP as built, 2 January 2027 |
| P12-2 | An "inactive since" date for assignments | Not stored | Accepted for the MVP as built, 2 January 2027 |
| Schedule | Collection every 15 minutes | The manager collects with a button. The command exists. No operating-system task is registered | **Decided 2 January 2027**: no automatic schedule in the MVP (decision 8) |

## 7. Readiness for PB05

The questions and reasons below are those of 20 December 2026, before PB05 was built.

| # | Question | Why it matters | BA decision |
| --- | --- | --- | --- |
| P5-1 | The backlog says **Needs correction**. The code says **Rejected** | One word for the status, the page and the documents | **Decided 2 January 2027**: **Needs correction** (decision 3) |
| P5-2 | Can the employee correct a returned week and send it again? How many times? | Only one pending cycle exists today. Migration 0008 allows one submission event for a week, so PB-05 needs its own migration | **Decided 2 January 2027**: correct and resubmit, with no limit on attempts (decision 3) |
| P5-3 | May the hours of a returned week be changed? Decisions are final and manual entries cannot be changed today | PB-03 rules must allow it for a returned week only | **Decided 2 January 2027**: a returned week can be corrected (decision 3) |
| P5-4 | Who may approve when the manager of the employee changes? | Same question as P4-3 (M13) | **Decided 2 January 2027**: the current manager approves (decision 4) |

## Approvals that do not exist

The BA decisions of 2 January 2027 are recorded above. No document in this repository carries a QA sign-off for the current version. The manual QA workbooks show "Not run", "Pending" or empty cells. Nobody has filled in a QA sign-off form. This review does not replace them.
