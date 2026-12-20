# Independent reassessment brief

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

For the independent reviewer · v2.6 · 19 December 2026

> **This is a task, not a result.** The second independent review has not been done. The review of `fcc0d4e` on 19 December 2026 was made by the tool that wrote most of the code. Everything in section 5 is a claim of the developer's side. Try to disprove it.

> **Update of 20 December 2026.** PB12 is merged into `main`. The Sprint 1 review corrected R04, R05 and R10 and changed the matching of Load Jira tasks, with migrations 0015 and 0016. Review the version that contains these migrations. Section 6 then has different values: 62 triggers, and the number of tests in the [regression test report](../../Sprint-1-Review/Regression-Test-Report.md). PR002 has 4 collected records in the real database. The review is still needed, because the same AI tool made these corrections too.

## 1. Your task

You reviewed PB12 at commit `afc5be8`. Your result was "not ready for manual QA", with findings F01 to F13 and documentation points D01 to D29. The code and documents were changed since then.

Decide again, from your own checks: **is this version ready for manual QA?** Any answer is welcome, also the same one as before.

## 2. Rules

- Report problems. Do not fix them, and do not commit to the branch.
- Work only in your own clone, in a temporary folder outside the project.
- Never open or change `db.sqlite3` in the project folder. You may copy it. Write down its SHA-256 before your first step and after your last one.
- Do not push, open a pull request, merge, or change Jira. Do not register a scheduled task.
- Do not review PB05 or ask for new features.
- Do not take results from the documents or from `Evidence`. Produce your own.
- If you could not check something, say so.

## 3. Prepare

Stop the web server of the project before you copy the database. In PowerShell:

```powershell
$project = "PATH OF THE PROJECT FOLDER"
$review  = Join-Path $env:TEMP "pb12-review"
Get-FileHash "$project\db.sqlite3" -Algorithm SHA256
git clone --branch feature/pb12-activity-monitoring $project $review
Set-Location $review
$py = "$project\.venv\Scripts\python.exe"
& $py manage.py test
```

The settings use the `db.sqlite3` next to `manage.py`. A command started with the clone's `manage.py` can only reach the clone's own file. Check your folder before every command.

| Database you need | How to get it |
| --- | --- |
| Fresh demo | `migrate`, `load_demo_data` and `load_pb02_data` in the clone |
| Copy of the real data | For section 5.2 you need the state at migration 0011. Copy `db.sqlite3.backup-pb12` from the project folder into a second clone and name it `db.sqlite3`. The current `db.sqlite3` is at 0014 and already has all project IDs |

## 4. What changed

| Range | Content |
| --- | --- |
| `afc5be8..c207c09` | Corrections of F01 to F04, F06, F08, F09 and F13, with migration 0012 |
| `c207c09..ea4ca03` | Documents |
| `ea4ca03..dafd63c` | Corrections of F10 and F11 with migration 0013, and the sample loader |
| `dafd63c..f42cf15` | Documents and the first version of this brief |
| `f42cf15..2238f76` | N03: new text of the message after a project rename |
| `2238f76..e8600c9` | Load Jira tasks of PB11 leaves out records with the ID of another project |
| `e8600c9..1ed2a87` | Documents and an earlier version of this brief |
| `1ed2a87..fcc0d4e` | Delayed, migration 0014, stricter sample loader and import of PB11, second check of the manager's access. Made with Codex |
| `fcc0d4e..4a88bdb` | Corrections R03, R06, R09, R08 and R07, one commit each |
| `4a88bdb..HEAD` | Documents and this brief |

`git diff afc5be8 HEAD -- portal` shows all code changes since your first review.

## 5. What to check

### 5.1 Your 13 findings

Repeat your own steps from the first review for each one. Then try variants that the new tests do not contain.

| Finding | The developer's side says | Main places |
| --- | --- | --- |
| F01 | Meetings and Jira work match by project ID, never by name | `pb02_activity` in `portal/activities.py`, migration 0012 |
| F02 | Work corrected to another project is hidden | `same_project` in `portal/progress.py` |
| F03 | Model and database refuse a record of another project | `ProjectActivity.clean`, trigger `pb12_activity_source` |
| F04 | Employee IDs are compared exactly | `file_activity` |
| F06 | The service accepts only the active manager of the project | `check_manager` |
| F08 | A meeting moved to a later end does not count yet | `finished` in `portal/progress.py` |
| F09 | A bad structure fails the run, a bad record is invalid | `read_sample_file`, `text`, `event_time` |
| F10 | More than 1,000,000 passed or failed tests in one run are invalid | `test_count`, `MAX_TEST_COUNT` in `portal/models.py` |
| F11 | The database refuses wrong lengths, numbers that are not whole, and impossible times | Migration 0013 |
| F13 | An empty `--project` is an error | `collect_project_activities.py` |
| F12 | Corrected. A successful run without visible activity has its own message | `last_runs` in `portal/activities.py` |
| F05, F07 | Not corrected. Documented as limitations | Implementation notes, section 7 |
| R06 | An unusable project name in a PB02 record is counted as invalid | `pb02_activity` |
| R07 | Delayed has one rule for three pages | `Project.is_delayed`, `project_status.html` |
| R09 | A project completed while the request waits gives a clear message | `project_collect` in `portal/views.py` |

### 5.2 Migrations and sample loader on the copy of the real data

1. Save every row of every table and every trigger before you start.
2. Run `migrate`. Compare.
3. Run `load_pb02_data`. Compare. Run it again and compare.
4. Run `check_records`, `collect_project_activities`, `PRAGMA integrity_check` and `PRAGMA foreign_key_check`.
5. Go back to migration 0011 and compare.

Questions:

- Did any employee, project, assignment, task, confirmed hour, draft, submitted timesheet or older sheet change?
- Did the loader replace a value that was already there?
- Can you make the loader give a record the ID of the wrong project? Try renamed projects, exchanged names, edited records, records added by hand and a database where PR001 is another project.
- Are the triggers of earlier stories still exactly the same?
- Can wrong values still be written with direct SQL? Try `INSERT`, `INSERT OR REPLACE` and `UPDATE` on both PB12 tables. Two gaps are already known, R04 and R05 in section 7. Are there more?
- Is there valid data that migrations 0013 and 0014 refuse by mistake?

### 5.3 Load Jira tasks in PB11

This part is corrected in commits `e8600c9` and `fcc0d4e`. The description is in the Implementation notes, section 8.

- Repeat the case on `f42cf15` and on the current version. Is the described effect correct and complete?
- Can a project still get tasks of another project, for example with a renamed or a new project?
- Does the correction harm normal use of PB11?

### 5.4 Earlier stories

- Do all 346 older tests still pass, and is no older test file changed? Compare with `2ea1c87`.
- Are suggestions, confirmation, submission and draft privacy the same with and without collected activity?
- Is it still true that viewing a page changes no business data?

### 5.5 Documents

- Are D01 to D29 really corrected?
- Compare the numbers and the statements about F10, F11, migration 0013, the loader and PB11 in all documents, workbooks and PDFs.
- Does any document claim more than was checked? Does one claim a human approval that did not happen?

## 6. Claims to compare with your results

Read this only after your own runs.

| Claim | Value |
| --- | --- |
| Complete suite | 476 tests pass: 346 older, 125 for PB12 and 5 for the PB11 correction |
| Triggers | 46 before PB12, 59 now |
| Deliberate faults | 45 of 52 noticed by the tests |
| Fresh demo, first collection | 46 read: 26 new, 2 already collected, 4 invalid, 9 unmatched, 5 skipped |
| Fresh demo, second collection | 0 new, 28 already collected |
| Copy of the real data, loader | 23 project IDs added, nothing else changed |
| Copy of the real data, first collection | 27 new, 8 unmatched |
| Foreign tasks that Load Jira tasks loads after a name is used again | 7 before the correction, 0 after it |

## 7. Already known as open

These points are not new findings. Say so if you think that one of them is rated wrong.

- D-04, changing the status of an existing task, waits for the Business Analyst. D-01 and D-06 to D-12 are not confirmed. For D-12: AC03 says overdue "items", and only the whole project is flagged (R01).
- Manual QA has not started. Other browsers, real phones and screen readers are not tested.
- The 15-minute schedule is not registered.
- Nothing has been collected in the real database yet.
- The same AI tool wrote the code, the corrections, the tests and the evidence. It also did a re-check, which does not replace your review.
- **R04.** `UPDATE OR REPLACE`, typed directly into the database, can exchange a linked meeting, Jira record or environment.
- **R05.** `INSERT OR REPLACE` on a project, typed directly into the database, can reopen a completed project.
- **R10.** Seven rules have no automated test of their own. Sanjay decided to document these three points. They are described in the Implementation notes, section 7.

## 8. Your report

Please give the report to Sanjay as one Markdown file, outside the repository.

1. **Result:** ready for manual QA, ready with conditions, or not ready. One paragraph with the reason.
2. **F01 to F13:** corrected, partly corrected, not corrected or not checked. With your evidence for each.
3. **New findings:** ID, severity, file and line, steps, expected, actual.
4. **Migrations and loader:** your comparison on the copy.
5. **PB11:** your opinion on impact and correction.
6. **Documents:** wrong or too strong statements.
7. **Not checked:** what and why.
8. **Safety:** SHA-256 of the real `db.sqlite3` before and after, and confirmation that nothing was pushed or changed.

| Severity | Meaning |
| --- | --- |
| High | Wrong figures, lost data, or private data visible |
| Medium | A function or a protection does not work in a realistic or forced case |
| Low | Small effect, or text only |
