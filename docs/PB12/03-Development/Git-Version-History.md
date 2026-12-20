# Git version history

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.6 · 19 December 2026

> **Update of 20 December 2026.** PB12 was merged into `main` with pull request 10 on 19 December 2026 at 22:40, commit `2f8f6fc`. The text below was written before the merge.

> **The branch is on GitHub.** Sanjay ordered the push of the corrections on 19 December 2026. There is no pull request, nothing is merged into `main`, and Jira has not been changed. These steps need Sanjay's approval.

## 1. Branch

| Item | Value |
| --- | --- |
| Repository | `smart-leave-time/New-Smart-Time` |
| Branch | `feature/pb12-activity-monitoring` |
| Started from | `2ea1c87` on `main`, the merge of pull request 9 |

## 2. Commits

All commits were made on 19 December 2026 after development had finished. They group the work by topic. They do not show the order in which it was written. Commits 7 to 13 were made later on the same day, after the independent review. Commit 14 was made with Codex. Commits 15 to 20 follow the review of commit 14.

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
| 13 | `1ed2a87` | PB-12: Document the known limitations N01 and N02 (MPMT-57) | 51 | 283 | 118 |
| 14 | `fcc0d4e` | PB-12: activity collection, progress monitoring and Delayed indicator | 87 | 1,401 | 693 |
| 15 | `3b59911` | PB-12: Ignore database copies with another ending (MPMT-57) | 1 | 1 | 0 |
| 16 | `7475077` | PB-12: Leave out PB02 records with an unusable project name (MPMT-57) | 2 | 24 | 2 |
| 17 | `c9b659f` | PB-12: Explain a collection refused for a project just completed (MPMT-57) | 2 | 25 | 1 |
| 18 | `5b799db` | PB-12: Say on the progress page where tasks come from (MPMT-57) | 2 | 18 | 1 |
| 19 | `4a88bdb` | PB-12: Show Delayed in the project list and on the project page (MPMT-57) | 8 | 36 | 13 |
| 20 | This version | PB-12: Correct the documents after the review of fcc0d4e (MPMT-57) | | | |

Commits 15 to 19 correct one finding each: R03, R06, R09, R08 and R07. Commit 20 cannot contain its own number. Show the complete history with this command:

```powershell
git log --oneline 2ea1c87..feature/pb12-activity-monitoring
```

The complete test suite was run on a clean clone of commits 5, 7 and 9, on a separate copy of the code of commits 12 and 14, and on a clean clone of commit 19. Commits 6, 8, 10, 13 and 20 contain documents only.

## 3. What is not in Git

`db.sqlite3`, `backups`, `.venv` and Python cache files are ignored. Since commit 15 this includes copies with another ending, such as `db.sqlite3.backup-pb12`. On branches without commit 15 Git still offers that file, so do not use `git add .` there. It holds password hashes and was never committed. PB12 adds no password and no key. The project already had a development `SECRET_KEY` in `config/settings.py` before PB12. It must be replaced before any real use.

An older stash on `main`, "Backup PB02 and PB03 documents before updating branches", existed before PB12 and was left alone.

## 4. Update another computer

Stop all writers and take a new backup on the target machine before any upgrade.

```powershell
git fetch origin
git switch feature/pb12-activity-monitoring
git pull --ff-only
New-Item -ItemType Directory -Force backups
Copy-Item -LiteralPath db.sqlite3 -Destination "backups\db-before-pb12-$(Get-Date -Format yyyyMMdd-HHmmss).sqlite3"
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py load_pb02_data
.\.venv\Scripts\python.exe manage.py check_records
.\.venv\Scripts\python.exe manage.py collect_project_activities
```

Stop the web server before you copy the database. Leave out the copy on a new installation, because there is no database yet. There, also run `load_demo_data` before `load_pb02_data`, see the [README](../README.md).

`migrate` applies 0012 through 0014. `load_pb02_data` adds the missing project ID to the existing PB02 sample records. It does this only if the project has the same ID and name as in the sample. It never replaces an ID and does not change records that somebody edited. If records stay without an ID, it says how many. `check_records` only reads. Without `load_pb02_data` their meetings and Jira work stay unmatched, and the first collection finds fewer new records.

**Sanjay's computer.** The database there is ready. Migrations 0012 to 0014 were applied on 19 December 2026 at 20:08. At 22:03 a new backup was made and `load_pb02_data` added the 23 missing project IDs. `check_records` found no differences, see `Evidence/review-corrections.txt`. Nothing has been collected there yet. On a copy the first collection saved 27 new activities.

**Other computers.** Until `migrate` and `load_pb02_data` are done, pages that read meetings or Jira work stop with the error "no such column".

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
- Delayed appears beside the saved status after the project end date until Completed (D-12 pending):
  in the project list, on the project page and on the progress page

## Database
Migration 0011 adds 2 tables and 6 triggers. Migration 0012 adds an empty
project ID column to the two PB-02 tables, one column to ProjectActivity and
1 trigger. Migration 0013 adds value checks. Migration 0014 strengthens them
and blocks INSERT OR REPLACE on saved and linked records. Back up before
migrating, then run load_pb02_data once. The loader fills only unchanged
sample rows when the project ID and name agree.

## Tests
476 tests passed: 346 earlier, 125 for PB12 and 5 for PB11.
Chrome showed the changed pages correctly at six widths, 320 to 1366 px.

## Reviews
An independent review of the first version found 13 issues (F01 to F13).
A later review of fcc0d4e found R01 to R13. It was not independent.
R03 and R06 to R09 are fixed, four of them with tests.
The current version has not been reviewed independently.

## Known limitations
- F05: showing a page can save the sign-in session
- F07: a database that stays locked loses the row of a failed run
- R04, R05: two commands typed directly into the database file get around
  the protection of collected history. No page or command does this
- R10: seven rules have no automated test of their own

## PB-11
Load Jira tasks checks both project name and ownership. See the implementation
notes for limits on older records without IDs.

## Still open
- D-04: changing a task's status needs the BA's decision and is not included
- BA confirmation of D-01 (new sample file) and D-06 to D-12
- Manual QA (26 checks) and an independent review of this version
- The 15-minute schedule is documented but not registered

Written with the help of AI tools (Claude Code and Codex). See the AI use log.
```

## 6. Text for Jira MPMT-57

```text
PB12 is ready for manual QA. The branch feature/pb12-activity-monitoring is
on GitHub. There is no pull request yet.

476 tests passed. The changed pages were checked in Chrome at 320 to 1366 px.
The findings R03 and R06 to R09 of the last review are fixed. R04, R05 and R10
are documented as known limitations.
The database on Sanjay's computer is at migration 0014 with complete project
IDs. Nothing has been collected there and no schedule is registered.

Next steps:
- Warun: decide D-04 and confirm D-01 and D-06 to D-12. For D-12: is it enough
  to flag the whole project, although AC03 says "items"?
- Nusaiba: 26 manual checks, see docs/PB12/04-Testing/QA-Handover.pdf
- Independent review of the current version
- Sanjay: approve the pull request and the merge

Please do not move this issue to Done before QA has signed.
```
