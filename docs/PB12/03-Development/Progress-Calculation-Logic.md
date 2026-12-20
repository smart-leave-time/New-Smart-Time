# Progress calculation logic

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.6 · 19 December 2026

The figures are in `portal/progress.py`. The function `progress_figures(project)` returns every figure for the page. It only reads. The Delayed rule is the property `Project.is_delayed` in `portal/models.py`.

## 1. Formulas

| Figure | Formula | When there is nothing |
| --- | --- | --- |
| Completion | Done tasks ÷ all tasks × 100 | "No tasks yet", with a link to the tasks of an open project |
| Pass rate | Passed ÷ (passed + failed) × 100 | "No test runs yet". With runs but no executed tests: "Not available" |
| Tests executed | Passed + failed | 0 |
| Commits, test runs | Number of saved activities | 0 |
| Jira worklogs | Linked Jira records with hours above 0 | 0 |
| Hours logged in Jira | Sum of those hours | 0.00 h |
| Meetings | Different meeting ID and date pairs | 0 |
| Assigned employees | Active assignments | 0 |
| Delayed (AC03, BR-26) | The end date precedes the current Sri Lanka date and the saved project status differs from Completed | No date means no label |

`percentage` uses `Decimal` and rounds half up to one decimal. 1 of 16 is 6.25%, shown as 6.3%. Python's normal `round` would give 6.2, because it rounds a half to the nearest even digit.

The project list, the project page and the progress page use the same property and the same small template, `project_status.html`, so they always agree. Delayed is calculated again on each view, independently of collection or task percentages. A project ending on 18 December can first show **Delayed** on 19 December. Marking it Completed removes the flag. D-12 awaits BA confirmation.

## 2. Which activity counts

`visible_activity` starts with all saved activity of the project. It leaves out:

- a linked meeting that is no longer accepted, or that was moved to an end in the future,
- linked Jira work that no longer has hours or activity,
- a linked record that was corrected to another project.

The first two are the rules PB02 uses for its suggestions. For the third, `same_project` needs the project ID of this project, and either the name from the time of linking or the project's name today. So renaming a project hides nothing, but a corrected record is hidden. It is not moved to the other project. The link stays saved, so the activity returns if the record is corrected back.

## 3. Meetings with several people

A meeting with three participants is stored as three activities. The automated tests use two participants, the browser check uses three. The project total counts it once, because it counts different meeting ID and date pairs. Each person's own row counts it once for that person.

Meeting hours are not added up, because overlapping meetings would be counted twice.

## 4. Order of recent activity

Newest day first, then latest time, then latest saved. Jira work has a date but no time, so it comes after the timed activities of the same day. The list stops at `RECENT_LIMIT`, which is 10.

Days and times are Sri Lanka time. A commit at 20:00 UTC on 14 December is shown as 15 December at 01:30.

## 5. Last successful collection

`last_runs` looks for runs of this project and runs of all projects that started after the project was created. For a completed project it ignores later runs, because they skip it.

The newest activity is never used for this, because a run can succeed and find nothing new.

## 6. Why the page stays fast

The database counts and adds. Python does not load every activity. The page uses the same number of queries for 1 commit and one employee as for 81 commits and two employees. A test checks this. A collection is different: it checks and saves each new activity, so it needs more queries when it finds more.

## 7. Example from the brief

| Figure | Input | Result |
| --- | --- | --- |
| Completion | 10 tasks: 1 To do, 3 In progress, 6 Done | 60% |
| Commits | 5, one of them listed twice in the source | 5 |
| Jira worklogs | 3.00, 2.00, 4.00 and 2.50 h | 4 worklogs, 11.50 h |
| Meetings | One with 3 participants and one with 1 | 2 |
| Tests | 44 passed and 4 failed, 48 passed and 4 failed | 100 tests, 92 passed, 8 failed, 92% |

This example is an automated test, with two participants in the first meeting. The browser check used three.

**Largest count.** One test run can have at most 1,000,000 passed and 1,000,000 failed tests. A larger number is invalid. SQLite adds whole numbers up to about 9 quintillion, so the totals are always safe (F10).

## 8. What the figures do not mean

Only task status decides completion. A commit, meeting or passed test never finishes a task. Counts are not a measure of how well someone works, so the page lists employees by ID and has no ranking.
