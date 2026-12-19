# Git version history

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.3 · 19 December 2026

> **Everything is local.** Nothing has been pushed. There is no pull request, and Jira has not been changed. Both need Sanjay's approval.

## 1. Branch

| Item | Value |
| --- | --- |
| Repository | `smart-leave-time/New-Smart-Time` |
| Branch | `feature/pb12-activity-monitoring` |
| Started from | `2ea1c87` on `main`, the merge of pull request 9 |

## 2. Commits

All commits were made on 19 December 2026 after development had finished. They group the work by topic. They do not show the order in which it was written. Commits 7 to 13 were made later on the same day, after the independent review.

| No. | Commit | Message | Files | Lines added | Lines removed |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | `14eb0d3` | PB-12: Add requirements, business rules and UML diagrams (MPMT-57) | 21 | 5,161 | 0 |
| 2 | `282b14e` | PB-12: Implement activity storage and sample data collection (MPMT-57) | 6 | 728 | 2 |
| 3 | `8b1ff5c` | PB-12: Implement manager project progress calculations (MPMT-57) | 1 | 147 | 0 |
| 4 | `4baa2c9` | PB-12: Build responsive project activity dashboard (MPMT-57) | 7 | 239 | 1 |
| 5 | `147afd1` | PB-12: Complete automated testing and regression verification (MPMT-57) | 4 | 1,320 | 0 |
| 6 | `afc5be8` | PB-12: Complete technical documentation and QA handover (MPMT-57) | 78 | 4,196 | 0 |
| 7 | `c207c09` | PB-12: Fix the findings of the independent review (MPMT-57) | 12 | 513 | 45 |
| 8 | `ea4ca03` | PB-12: Update the documentation after the independent review (MPMT-57) | 96 | 1,345 | 844 |
| 9 | `dafd63c` | PB-12: Limit test counts, check values in the database and confirm project IDs (MPMT-57) | 6 | 294 | 17 |
| 10 | `f42cf15` | PB-12: Update the documentation and prepare the second review (MPMT-57) | 88 | 1,062 | 501 |
| 11 | `2238f76` | PB-12: Correct the message after a project rename (MPMT-57) | 2 | 12 | 3 |
| 12 | `e8600c9` | PB-11: Load Jira tasks leaves out work of other projects (MPMT-57) | 3 | 70 | 5 |
| 13 | See below | PB-12: Document the known limitations N01 and N02 (MPMT-57) | | | |

Commit 13 contains this document, so its own number cannot be written here. Show it with:

```powershell
git log --oneline 2ea1c87..feature/pb12-activity-monitoring
```

The complete test suite was run on a clean clone of commits 5, 7 and 9, and on a separate copy of the code of commit 12. Commits 6, 8, 10 and 13 contain documents only.

## 3. What is not in Git

`db.sqlite3`, `backups`, `.venv` and Python cache files are ignored. PB12 adds no password and no key. The project already had a development `SECRET_KEY` in `config/settings.py` before PB12. It must be replaced before any real use.

An older stash on `main`, "Backup PB02 and PB03 documents before updating branches", existed before PB12 and was left alone.

## 4. Update another computer

After the branch is available there:

```powershell
git switch feature/pb12-activity-monitoring
New-Item -ItemType Directory -Force backups
Copy-Item db.sqlite3 backups\db-before-0012.sqlite3
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py load_pb02_data
.\.venv\Scripts\python.exe manage.py check_records
.\.venv\Scripts\python.exe manage.py collect_project_activities
```

Stop the web server before you copy the database. Leave out the copy on a new installation, because there is no database yet. There, also run `load_demo_data` before `load_pb02_data`, see the [README](../README.md).

`migrate` applies 0012 and 0013. `load_pb02_data` adds the missing project ID to the existing PB02 sample records. It does this only if the project has the same ID and name as in the sample. It never replaces an ID and does not change records that somebody edited. If records stay without an ID, it says how many. `check_records` only reads. Without `load_pb02_data` their meetings and Jira work stay unmatched, and the first collection finds fewer new records.

**Sanjay's computer.** The real database has migration 0011 but not 0012 and 0013. All steps were tried on fresh copies of it, see `Evidence/database-copy-check.txt`. Expected there: 23 project IDs added and 27 new activities. Until the backup, `migrate` and `load_pb02_data` are done, pages that read meetings or Jira work stop with the error "no such column".

**Going back.** Stop the server and copy the backup over `db.sqlite3`, then use the earlier code. Without a backup, `manage.py migrate portal 0011` removes only the corrections. `manage.py migrate portal 0010` removes the two PB12 tables, their collected activity and the run history. All other records stay. Then switch to the earlier branch.

## 5. Text for the pull request

**Title:** PB-12: Collect work activities and monitor project progress (MPMT-57)

```text
## What
Managers get a progress page for each of their projects: tasks by status,
completion, commits, Jira work, meetings, test results, team activity and the
10 latest activities.

- One collection service for the schedule, the command and the button
- Meetings and Jira work are linked to the PB-02 records, not copied
- Work is matched by project ID, never by project name
- Every collection is recorded, also with 0 new records or an error (except F07)
- Viewing a page never changes business data
- Timesheets are not read or changed

## Database
Migration 0011 adds 2 tables and 6 triggers. Migration 0012 adds an empty
project ID column to the two PB-02 tables, one column to ProjectActivity and
1 trigger. Migration 0013 adds 3 triggers that check values. No existing row is
changed. Back up db.sqlite3, run migrate, then run load_pb02_data once. The
loader fills an ID only if the project has the same ID and name.

## Tests
462 tests pass: 346 existing, 113 new for PB-12 and 3 for PB-11.
40 browser checks passed in Chrome from 320 to 1366 px, before the last two
small corrections.

## Independent review
Another AI tool reported 13 findings on afc5be8. 10 are fixed, each with a test
that failed before. F05, F07 and F12 are documented limitations.
A re-check by the same AI tool that wrote PB-12 found N01 to N03. N03 is fixed.
N01 and N02 are documented limitations: direct SQL with INSERT OR REPLACE gets
around the protection of saved activity, and three unusual values are accepted.
The corrections have not been reviewed independently.

## PB-11
Load Jira tasks leaves out records with the ID of another project, so a project
name that is used again brings in no foreign tasks. It needs migration 0012 and
load_pb02_data, because records without an ID are still found by name.

## Still open
- D-04: changing a task's status needs the BA's decision and is not included
- BA confirmation of D-01 (new sample file) and D-06 to D-11
- Manual QA (26 checks) and a review of the corrections
- The 15-minute schedule is documented but not registered

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```

## 6. Text for Jira MPMT-57

```text
Development of PB-12 is finished on the local branch
feature/pb12-activity-monitoring. It is not pushed yet.

Automated tests: 462 passed, 0 failed (346 existing, 113 new, 3 for PB-11).
Browser checks in Chrome: 40 passed, 0 failed.
Independent review: 13 findings, 10 fixed, 3 documented as limitations.
Re-check by the same AI tool: 3 more points, 1 fixed, 2 documented (N01, N02).

Next steps:
- Warun: decide D-04 and confirm D-01 and D-06 to D-11
- Nusaiba: 26 manual checks, see docs/PB12/02-Developer/QA-Handover.pdf
- Independent review of the corrections
- Sanjay: approve the database update, the push and the pull request

Please do not move this issue to Done before QA has signed.
```
