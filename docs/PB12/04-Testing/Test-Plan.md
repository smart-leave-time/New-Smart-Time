# Test plan

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Nusaiba, QA · v2.6 · 19 December 2026

> **Draft prepared by the developer's side. Nusaiba decides about the final plan.**

## 1. Goal

Show that the three backlog criteria are met, that draft timesheets stay private, and that PB01 to PB04 and PB11 still work.

## 2. What is tested

| In scope | Not in scope |
| --- | --- |
| Collection by schedule command, command and button | Real GitHub, Jira, calendar and test tools |
| Matching, duplicates, left-out records, run history | Windows Task Scheduler itself |
| Progress, Delayed at local midnight, missing dates and all four project statuses | Individual task deadlines and large-volume load tests |
| Access, CSRF and draft privacy | PB05 approval and leave features |
| Migrations through 0014, including replacement and invalid input checks | Changing an existing task status (D-04) |
| Regression, session-only changes and persistent lock behavior | Operating-system scheduling and disaster recovery |

## 3. Types of testing

| Type | Who | Tool | State |
| --- | --- | --- | --- |
| Unit, database, view and integration tests | Developer | Django test runner | 476 passed |
| Deliberate faults in copies of the code | Developer | Script | 45 of 52 noticed. Seven rules have no test of their own (R10) |
| Browser checks | Developer | Chrome, and Edge for the version before the last corrections | Passed at the tested widths |
| Sample data check | Developer | Separate calculation | Done, all equal |
| Manual functional tests | QA | [Checklist](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB12/04-Testing/Manual-Testing-Checklist.xlsx), 26 checks | **Open** |
| Other browsers, real phone, screen reader | QA | By hand | **Open** |
| Acceptance | BA and QA | Backlog criteria | **Open** |

## 4. Test data

Use a fresh test copy, as described in the [QA handover](QA-Handover.md). The expected figures are in [Sample data](../01-Requirements/Sample-Data.xlsx). All people and projects are fictional. Never test with the shared database.

## 5. Order

| Step | Checks | Reason |
| ---: | --- | --- |
| 1 | M03, M25 | They need a database where nothing was collected. **Do not run the collect command before them** |
| 2 | M04, M05, M06, M07, M08 | M04 is the first collection. Then the main figures |
| 3 | M12 to M17 | Access and privacy |
| 4 | M01, M02, M09 to M11, M20 to M23, M26 | Page, screens and regression |
| 5 | M18, M19, M24 | They change the test data |

## 6. Start and end

**Start** when Sanjay has approved the corrected version and the test copy is prepared. Nothing may be collected yet. Check M04 must then show 46 read and 26 new.

**End** when all 26 checks have a result, every High and Medium defect is fixed and retested, and Low defects are fixed or accepted by the team.

**Stop** if the first collection (M04) gives other numbers on a fresh database, if a draft timesheet is visible to a manager, or if the portal does not start. Report it at once.

## 7. Severity

| Level | Meaning | Example |
| --- | --- | --- |
| High | Wrong figures, lost data, or private data visible | A manager sees a draft |
| Medium | A function does not work, but there is another way | The button fails, the command works |
| Low | Small text or layout problem | Two labels are too close |

## 8. Risks

| Risk | What reduces it |
| --- | --- |
| Figures are compared with a used database | Always start with a fresh copy |
| The developer's automated tests miss a problem. Seven rules have no test of their own | Manual checks by a different person |
| Time before the sprint review is short | Do steps 1 to 3 first |
