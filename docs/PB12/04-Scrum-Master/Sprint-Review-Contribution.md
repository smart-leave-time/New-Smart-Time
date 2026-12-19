# Sprint review contribution

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Prepared for Miyashi, Scrum Master · v2.3 · 19 December 2026

> **Input for the meeting. The meeting has not been recorded here.** Feedback and decisions are empty until the team writes them.

## 1. Goal of the story

A manager sees project activity and completion in one place and can notice delays early.

## 2. What can be shown

- The schedule command collects commits, Jira work, meetings and test runs from sample data.
- The manager opens **View progress** and sees tasks, activity, test results and recent work.
- Collecting again adds nothing.
- Another manager and an employee are refused.
- The employee's draft timesheet stays private and does not depend on the manager.

The steps are in the [Demo and viva guide](../02-Developer/Demo-and-Viva-Guide.md).

## 3. State

| Part | State |
| --- | --- |
| Development and automated tests | Corrected after the independent review. 462 tests pass |
| Independent review | Done on the first version, 13 findings. 10 corrected, 3 known limitations. The second review is prepared, not done |
| Re-check by the same AI tool | 3 more points. 1 corrected, 2 known limitations (N01, N02). Load Jira tasks of PB11 is corrected too |
| BA confirmation | Open |
| Manual QA | Open |
| Migrations on the real database, push and merge | Open, need Sanjay's approval |

## 4. Questions for the review

1. Should managers be able to change the status of an existing task (D-04)?
2. Is one decimal place for percentages right (D-06)?
3. Are 10 recent activities enough (D-08)?
4. How long should the run history be kept (D-11)?

## 5. To fill in during the meeting

| Field | Entry |
| --- | --- |
| Date and people | |
| Feedback | |
| Decisions | |
| New backlog items | |
