# Sprint review contribution

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Prepared for Miyashi, Scrum Master · v2.6 · 19 December 2026

> **Input for the meeting. The meeting has not been recorded here.** Feedback and decisions are empty until the team writes them.

## 1. Goal of the story

A manager sees project activity and completion in one place and can notice delays early.

## 2. What can be shown

- The schedule command collects commits, Jira work, meetings and test runs from sample data.
- The manager opens **View progress** and sees tasks, activity, test results and recent work.
- Collecting again adds nothing.
- A project past its end date shows **Delayed** in the project list, on the project page and on the progress page.
- Another manager and an employee are refused.
- The employee's draft timesheet stays private and does not depend on the manager.

The steps are in the [Demo and viva guide](../../05-Study-Materials/Demo-and-Viva-Guide.md).

## 3. State

| Part | State |
| --- | --- |
| Development and automated tests | 476 tests passed |
| Review | The first version was reviewed independently (F01 to F13). The last review (R01 to R13) was not independent. Human sign-off pending |
| Last corrections | R03 and R06 to R09 fixed. R04, R05 and R10 are known limitations, together with F05 and F07 |
| BA confirmation | Open |
| Manual QA | Open |
| Real database | At migration 0014 with complete project IDs. Nothing collected there yet |
| GitHub | Branch pushed. Pull request and merge need Sanjay's approval |

## 4. Questions for the review

1. Should managers be able to change the status of an existing task (D-04)?
2. Is one decimal place for percentages right (D-06)?
3. Are 10 recent activities enough (D-08)?
4. How long should the run history be kept (D-11)?
5. AC03 says overdue "items". Is it enough to flag the whole project, or must single tasks be flagged too? Tasks have no due date today.
6. Should an open project show Delayed after its end date, including Planned and On hold projects and those with every task Done (D-12)?

## 5. To fill in during the meeting

| Field | Entry |
| --- | --- |
| Date and people | |
| Feedback | |
| Decisions | |
| New backlog items | |
