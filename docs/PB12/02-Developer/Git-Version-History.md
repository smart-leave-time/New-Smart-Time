# Git version history

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.0 · 19 December 2026

> **Everything is local.** Nothing has been pushed. There is no pull request, and Jira has not been changed. Both need Sanjay's approval.

## 1. Branch

| Item | Value |
| --- | --- |
| Repository | `smart-leave-time/New-Smart-Time` |
| Branch | `feature/pb12-activity-monitoring` |
| Started from | `2ea1c87` on `main`, the merge of pull request 9 |

## 2. Commits

All commits were made on 19 December 2026 after development had finished. They group the work by topic. They do not show the order in which it was written.

| No. | Commit | Message | Files | Lines added | Lines removed |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | `14eb0d3` | PB-12: Add requirements, business rules and UML diagrams (MPMT-57) | 21 | 5,161 | 0 |
| 2 | `282b14e` | PB-12: Implement activity storage and sample data collection (MPMT-57) | 6 | 728 | 2 |
| 3 | `8b1ff5c` | PB-12: Implement manager project progress calculations (MPMT-57) | 1 | 147 | 0 |
| 4 | `4baa2c9` | PB-12: Build responsive project activity dashboard (MPMT-57) | 7 | 239 | 1 |
| 5 | `147afd1` | PB-12: Complete automated testing and regression verification (MPMT-57) | 4 | 1,320 | 0 |
| 6 | See below | PB-12: Complete technical documentation and QA handover (MPMT-57) | | | |

Commit 6 contains this document, so its own number cannot be written here. Show it with:

```powershell
git log --oneline 2ea1c87..feature/pb12-activity-monitoring
```

The complete test suite was run on a clean clone of commit 5. Commit 6 adds documents only.

## 3. What is not in Git

`db.sqlite3`, `backups`, `.venv` and Python cache files are ignored. No password or key is in a commit.

An older stash on `main`, "Backup PB02 and PB03 documents before updating branches", existed before PB12 and was left alone.

## 4. Update another computer

After the branch is available there:

```powershell
git switch feature/pb12-activity-monitoring
New-Item -ItemType Directory -Force backups
Copy-Item db.sqlite3 backups\db-before-0011.sqlite3
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check_records
.\.venv\Scripts\python.exe manage.py collect_project_activities
```

Stop the web server before you copy the database. Leave out the copy on a new installation, because there is no database yet.

**Going back.** `manage.py migrate portal 0010` removes the two PB12 tables, their collected activity and the run history. All other records stay. Then switch to the earlier branch.

## 5. Text for the pull request

**Title:** PB-12: Collect work activities and monitor project progress (MPMT-57)

```text
## What
Managers get a progress page for each of their projects: tasks by status,
completion, commits, Jira work, meetings, test results, team activity and the
10 latest activities.

- One collection service for the schedule, the command and the button
- Meetings and Jira work are linked to the PB-02 records, not copied
- Every collection is recorded, also with 0 new records or an error
- Viewing a page never changes data
- Timesheets are not read or changed

## Database
Migration 0011 adds 2 tables and 6 triggers. No existing table is changed.
Back up db.sqlite3 before running migrate.

## Tests
429 tests pass: 346 existing and 83 new.
40 browser checks pass in Chrome from 320 to 1366 px.

## Still open
- D-04: changing a task's status needs the BA's decision and is not included
- BA confirmation of D-01 (new sample file) and D-06 to D-11
- Manual QA (26 checks) and an independent review
- The 15-minute schedule is documented but not registered

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

## 6. Text for Jira MPMT-57

```text
Development of PB-12 is finished on the local branch
feature/pb12-activity-monitoring. It is not pushed yet.

Automated tests: 429 passed, 0 failed (346 existing, 83 new).
Browser checks in Chrome: 40 passed, 0 failed.

Next steps:
- Warun: decide D-04 and confirm D-01 and D-06 to D-11
- Nusaiba: 26 manual checks, see docs/PB12/02-Developer/QA-Handover.pdf
- Independent code review
- Sanjay: approve the push and the pull request

Please do not move this issue to Done before QA has signed.
```
