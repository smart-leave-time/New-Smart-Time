# PB-11 test evidence

## Manual testing

**Nusaiba (QA)** manually tested all 41 cases for this feature. See the [Sprint 1 manual results](../../README.md#manual-qa).

## Browser run archive

**41 of 41 cases passed.** Test sheet: [QA-Test-Cases-PB-11-Projects-and-assignment.xlsx](../Test-Cases/QA-Test-Cases-PB-11-Projects-and-assignment.xlsx)

Run on 21 December 2026 in Google Chrome on a local test copy (code commit `5eebfa8`, sample data). An automated browser script (Claude AI) carried out the steps. The table and screenshots below document that run.

| Case | What was tested | Result | Actual outcome | Screenshots |
| --- | --- | --- | --- | --- |
| TC-01 | Manager sees own projects | Pass | PR001, PR002 and PR004 are listed with the correct dates and status. PR003 is not there. | [TC-01](PB-11-TC-01.jpg) |
| TC-02 | Second manager sees only their project | Pass | M02 can see only PR003 Analytics. | [TC-02](PB-11-TC-02.jpg) |
| TC-03 | Employee views assigned projects | Pass | E01 sees PR001 (Developer, 30.00 h) and PR004 (Team member, 6.00 h) with the links. | [TC-03](PB-11-TC-03.jpg) |
| TC-04 | Second employee views assigned projects | Pass | E02 sees only PR002 Mobile, Developer, 24.00 h with two links. | [TC-04](PB-11-TC-04.jpg) |
| TC-05 | Third employee views assigned projects | Pass | E03 sees only PR003 Analytics, Data analyst, 32.00 h and manager Isha Dias. | [TC-05](PB-11-TC-05.jpg) |
| TC-06 | Create a project with a blank ID | Pass | "Project PR005 created." All the details entered are shown and the end date is Open. | [TC-06](PB-11-TC-06.jpg) |
| TC-07 | Create with your own ID | Pass | "Project WEB-01 created." The ID was changed to capital letters. | [TC-07](PB-11-TC-07.jpg) |
| TC-08 | Required fields | Pass | "This field is required." came under Name and Start date only. | [TC-08](PB-11-TC-08.jpg) |
| TC-09 | Duplicate name | Pass | Error "A project with this name already exists." | [TC-09](PB-11-TC-09.jpg) |
| TC-10 | Duplicate ID | Pass | Error "This project ID is already in use." | [TC-10](PB-11-TC-10.jpg) |
| TC-11 | Invalid ID | Pass | Error says to start with a letter or number. | [TC-11](PB-11-TC-11.jpg) |
| TC-12 | End date before start date | Pass | Error "End date cannot be before the start date." Not saved. | [TC-12](PB-11-TC-12.jpg) |
| TC-13 | Edit a project | Pass | "Project details saved." Shows On hold and Revised. The edit form has no Project ID box. | [TC-13](PB-11-TC-13.jpg) |
| TC-14 | Edit to a name already used | Pass | Error came for the same name. PR002 is still named Mobile. | [TC-14a](PB-11-TC-14a.jpg) · [TC-14b](PB-11-TC-14b.jpg) |
| TC-15 | Add a work environment | Pass | "Work environment added." Docs is listed and its link goes to https://docs.example.com. | [TC-15](PB-11-TC-15.jpg) |
| TC-16 | Environment types | Pass | Types are Jira, GitHub, Calendar, Test runner and Other. The form has only Type, Name and Link. | [TC-16](PB-11-TC-16.jpg) |
| TC-17 | Duplicate environment | Pass | Error "This environment is already listed." The old link did not change. | [TC-17](PB-11-TC-17.jpg) |
| TC-18 | Invalid link | Pass | Error "Enter a valid URL." Not saved. | [TC-18](PB-11-TC-18.jpg) |
| TC-19 | Assign an employee | Pass | "E02 added to the team." Tester, 4.00 h, 28.00 h of 28.00 h. No warning. | [TC-19](PB-11-TC-19.jpg) |
| TC-20 | Assign the same employee again | Pass | Assignment was updated and a warning came: 32.00 h is 4.00 h over capacity. Still only one E02 row. | [TC-20](PB-11-TC-20.jpg) |
| TC-21 | Only own employees can be chosen | Pass | Only E01 and E02 are in the list. E03 is not there. | [TC-21](PB-11-TC-21.jpg) |
| TC-22 | Planned hours limits | Pass | -1 gave the error for less than 0. 168.01 gave the error for more than 168. 0 was saved. Changed back to 30 after. | [TC-22a](PB-11-TC-22a.jpg) · [TC-22b](PB-11-TC-22b.jpg) · [TC-22c](PB-11-TC-22c.jpg) |
| TC-23 | Role is required | Pass | "This field is required." E01 still has Developer and 30.00 h. | [TC-23](PB-11-TC-23.jpg) |
| TC-24 | Make an assignment inactive | Pass | E01 shows Inactive. E01 could see only PR004. After making it active again PR001 came back. | [TC-24a](PB-11-TC-24a.jpg) · [TC-24b](PB-11-TC-24b.jpg) · [TC-24c](PB-11-TC-24c.jpg) |
| TC-25 | Add a manual task | Pass | "Task added." PT-1 is listed as Manual and In progress is 1. | [TC-25](PB-11-TC-25.jpg) |
| TC-26 | Duplicate task key | Pass | Error said the task key is already used. Only one PT-1. | [TC-26](PB-11-TC-26.jpg) |
| TC-27 | Assignee list | Pass | The list has Unassigned, E01 and E02 only. No E03. | [TC-27](PB-11-TC-27.jpg) |
| TC-28 | Load Jira tasks | Pass | "7 Jira tasks loaded." All are for E01. JT05 is To do and the others are In progress. | [TC-28](PB-11-TC-28.jpg) |
| TC-29 | Load Jira tasks again | Pass | "No new Jira tasks found for Portal." No copies. | [TC-29](PB-11-TC-29.jpg) |
| TC-30 | Project with no Jira work | Pass | No Jira tasks were found for Internal and it says No tasks yet. | [TC-30](PB-11-TC-30.jpg) |
| TC-31 | Employee sees only own tasks | Pass | E01 sees the 7 Jira tasks and PT-1. E02 sees "No tasks assigned to you." | [TC-31a](PB-11-TC-31a.jpg) · [TC-31b](PB-11-TC-31b.jpg) |
| TC-32 | Task rows cannot be edited on the page | Pass | There are no edit or delete buttons in the task rows. | [TC-32](PB-11-TC-32.jpg) |
| TC-33 | Complete a project | Pass | Saved and it says "This project is completed." All the add and edit options are gone. | [TC-33](PB-11-TC-33.jpg) |
| TC-34 | Completed project cannot be edited | Pass | It went back to PR004 with "Completed projects are read-only." | [TC-34](PB-11-TC-34.jpg) |
| TC-35 | Completed project hours not counted | Pass | E01 changed from 36.00 h to 30.00 h of 40.00 h. | [TC-35](PB-11-TC-35.jpg) |
| TC-36 | Other manager's project | Pass | PR001 gave Access denied. PR999 gave the same page. | [TC-36a](PB-11-TC-36a.jpg) · [TC-36b](PB-11-TC-36b.jpg) |
| TC-37 | Wrong role | Pass | E01 got "Access denied." M01 also got "Access denied." | [TC-37a](PB-11-TC-37a.jpg) · [TC-37b](PB-11-TC-37b.jpg) |
| TC-38 | Signed out | Pass | Sign in page opened. No project details. | [TC-38](PB-11-TC-38.jpg) |
| TC-39 | Inactive member cannot get a new task | Pass | E01 was not in the Assignee list when inactive, but the old tasks still show E01. After making it active E01 was in the list again. | [TC-39a](PB-11-TC-39a.jpg) · [TC-39b](PB-11-TC-39b.jpg) |
| TC-40 | Jira tasks of an inactive member | Pass | "2 Jira tasks loaded." JT06 and JT09 are In progress and Unassigned. | [TC-40](PB-11-TC-40.jpg) |
| TC-41 | Reused project name takes no Jira tasks | Pass | Rename was saved with a warning about the Jira activity of "Portal". New project Portal got no Jira tasks from PR001. | [TC-41a](PB-11-TC-41a.jpg) · [TC-41b](PB-11-TC-41b.jpg) |
