# PB-12 test evidence

## Manual testing

**Nusaiba (QA)** manually tested all 24 cases for this feature. See the [Sprint 1 manual results](../../README.md#manual-qa).

## Browser run archive

**24 of 24 cases passed.** Test sheet: [QA-Test-Cases-PB-12-Activities-and-monitoring.xlsx](../Test-Cases/QA-Test-Cases-PB-12-Activities-and-monitoring.xlsx)

Run on 21 December 2026 in Google Chrome on a local test copy (code commit `5eebfa8`, sample data). An automated browser script (Claude AI) carried out the steps. The table and screenshots below document that run.

| Case | What was tested | Result | Actual outcome | Screenshots |
| --- | --- | --- | --- | --- |
| TC-01 | Open the progress page | Pass | Progress page of PR001 opened with the Collect activity button. Back to project returned to PR001. | [TC-01a](PB-12-TC-01a.jpg) · [TC-01b](PB-12-TC-01b.jpg) |
| TC-02 | Opening the page collects nothing | Pass | Reloaded 3 times and all figures were 0 every time. | [TC-02](PB-12-TC-02.jpg) |
| TC-03 | Suggestions do not need collection | Pass | 11 suggestions came without collecting anything. | [TC-03](PB-12-TC-03.jpg) |
| TC-04 | First collection by command | Pass | Command read 46 records: 26 new, 2 already collected, 4 invalid, 9 unmatched and 5 skipped. The reasons were listed. | [TC-04](PB-12-TC-04.jpg) |
| TC-05 | Figures after the command | Pass | Commits 5, worklogs 5, 15.50 h, meetings 5, test runs 0. Last collection says started by the command. | [TC-05](PB-12-TC-05.jpg) |
| TC-06 | Collect with the button | Pass | 3 new activities collected and 18 already collected. It says started by you. | [TC-06](PB-12-TC-06.jpg) |
| TC-07 | Collect again adds nothing | Pass | "No new activity found. 21 already collected." The figures did not change. The time changed from 19:15 to 19:16. | [TC-07](PB-12-TC-07.jpg) |
| TC-08 | Activity totals | Pass | Commits 6, worklogs 5, 15.50 h, meetings 5 and test runs 2. | [TC-08](PB-12-TC-08.jpg) |
| TC-09 | Test results | Pass | 100 tests executed, 92 passed, 8 failed. Pass rate 92%. | [TC-09](PB-12-TC-09.jpg) |
| TC-10 | Team activity | Pass | Ravi Perera and Maya Fernando are listed in ID order with the right counts and latest activity. | [TC-10](PB-12-TC-10.jpg) |
| TC-11 | Recent activity | Pass | 10 rows, newest first. The first is Navigation tests on 17 Dec, 48 passed and 4 failed. | [TC-11](PB-12-TC-11.jpg) |
| TC-12 | Task completion % | Pass | With no tasks it said completion is calculated once the project has tasks. After adding 3 tasks it shows 33.3% complete, 1 of 3 done. | [TC-12a](PB-12-TC-12a.jpg) · [TC-12b](PB-12-TC-12b.jpg) |
| TC-13 | Collecting does not add tasks | Pass | After collecting it still said No tasks yet. First Load Jira tasks gave 7 tasks. Second time no new tasks. | [TC-13a](PB-12-TC-13a.jpg) · [TC-13b](PB-12-TC-13b.jpg) · [TC-13c](PB-12-TC-13c.jpg) |
| TC-14 | Inactive employee keeps history | Pass | No new activity. E02 is still in the team list marked Inactive with the same counts. | [TC-14](PB-12-TC-14.jpg) |
| TC-15 | Delayed project | Pass | With end date 20 Dec the project page showed Active and Delayed. Projects list also showed Delayed. Progress page also showed it. Delayed was gone with today, tomorrow and blank end dates. | [TC-15a](PB-12-TC-15a.jpg) · [TC-15b](PB-12-TC-15b.jpg) · [TC-15c](PB-12-TC-15c.jpg) · [TC-15d](PB-12-TC-15d.jpg) · [TC-15e](PB-12-TC-15e.jpg) · [TC-15f](PB-12-TC-15f.jpg) |
| TC-16 | Empty project | Pass | It says no environment is connected so there is nothing to collect, no team members and no activity. | [TC-16](PB-12-TC-16.jpg) |
| TC-17 | Delayed not shown for completed | Pass | Status is Completed and no Delayed label on the project page, the list and the progress page. | [TC-17a](PB-12-TC-17a.jpg) · [TC-17b](PB-12-TC-17b.jpg) · [TC-17c](PB-12-TC-17c.jpg) |
| TC-18 | Completed project is read-only | Pass | Figures are still there but no Collect activity button. It says completed projects are read-only. | [TC-18](PB-12-TC-18.jpg) |
| TC-19 | Manager opens another manager's project | Pass | PR003 gave Access denied. PR999 gave the same page. | [TC-19a](PB-12-TC-19a.jpg) · [TC-19b](PB-12-TC-19b.jpg) |
| TC-20 | Second manager | Pass | M02 got Access denied. | [TC-20](PB-12-TC-20.jpg) |
| TC-21 | Employee cannot open progress | Pass | No progress link in the menu or My Projects. The address gave "Access denied." | [TC-21a](PB-12-TC-21a.jpg) · [TC-21b](PB-12-TC-21b.jpg) |
| TC-22 | Signed out | Pass | Signed out visit opened the sign in page. After sign out and Back no private page was shown. | [TC-22a](PB-12-TC-22a.jpg) · [TC-22b](PB-12-TC-22b.jpg) |
| TC-23 | Collect address in the address bar | Pass | The page did not open. The browser showed HTTP error 405. The figures are the same as before. | [TC-23a](PB-12-TC-23a.jpg) · [TC-23b](PB-12-TC-23b.jpg) |
| TC-24 | Draft timesheets stay private | Pass | E01 had a draft with 4.25 hours but nothing of it is on the progress page. Jira hours still 15.50. The draft is also not on the manager dashboard. | [TC-24a](PB-12-TC-24a.jpg) · [TC-24b](PB-12-TC-24b.jpg) |
