# Demo and viva guide

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Written for the team members who present PB12 · v2.6 · 19 December 2026

The demonstration takes about 8 minutes. The full list of 38 viva questions is in the [Technical study guide](Technical-Study-Guide.md), chapter 27.

## 1. Prepare

Do this 15 minutes before the presentation. Use a **copy** of the project folder, so the shared data stays unchanged.

1. Start the portal: `.\.venv\Scripts\python.exe manage.py runserver`
2. Open two browser profiles. One is for M01 and one is for E01. Passwords are set privately with `manage.py changepassword` and are never shown on a slide.
3. As M01, open **PR001 Portal** and check that GitHub, Jira and Calendar are connected.
4. Select **Load Jira tasks** if the project has no tasks.
5. Add one small task with the status **Done**. An existing task cannot be set to Done yet (decision D-04).
6. Open a PowerShell window in the project folder with large text.

Without step 5, completion shows 0%. That is correct, but less interesting.

## 2. Show

| Min | Do | Say |
| ---: | --- | --- |
| 0 | Show the story | "A manager must see project activity in one place and notice delays early." |
| 1 | M01 opens PR001 | "PB11 gave us the project, its tools, the team and the tasks." |
| 2 | Select **View progress** | "Nothing is collected by opening the page. It only reads project data." |
| 3 | Run `manage.py collect_project_activities` | "This is what the schedule runs every 15 minutes. Each record is counted once. Left-out records show the reason." |
| 4 | Reload the page | "Completion comes only from tasks. Commits, meetings and tests are supporting information." |
| 5 | Select **Collect activity** | "No new activity. The same record is never saved twice, and the collection time is updated." The page shows hours and minutes, so wait one minute to see it |
| 6 | Open `/manager/projects/PR003/progress/` | "PR003 belongs to another manager. The server refuses it, and an unknown ID looks the same." |
| 7 | Switch to E01, open My Timesheet | "The same meetings and Jira work are suggestions here. The draft is private until it is submitted." |
| 8 | Name the limits | "Sample data only. Changing a task's status waits for the BA. PB05 is the next story." |

## 3. Who speaks

| Person | Part |
| --- | --- |
| Warun, BA | The problem, the story, the 16 steps and the rules |
| Sanjay, Developer | The demonstration, the design and the code |
| Nusaiba, QA | How it was tested. Use only results that are written down |
| Miyashi, Scrum Master | Sprint goal, Definition of Done, what is still open |

## 4. If something goes wrong

| Problem | Do this |
| --- | --- |
| The portal does not start | Show the screenshots in the [Evidence](../04-Testing/Evidence) folder and say that they are screenshots |
| The figures are different from the workbook | Say that this database already has its own team and tasks. Expected values in the workbook are for a fresh demo |
| "The database was busy" | Wait a moment and select the button again. Explain the write lock |
| You do not know an answer | Say "I am not sure. I would check this file" and open it |

## 5. The questions you will probably get

| Question | Short answer |
| --- | --- |
| Is it connected to the real GitHub? | No. Sample data, as the story says |
| Is this employee surveillance? | No. It shows project activity only. No screenshots, keystrokes or scores |
| How do you prevent duplicates? | Saved IDs, a write lock and a unique rule in the database |
| Why does the employee not need the manager to collect first? | PB02 reads the same tables directly |
| How is completion calculated? | Done tasks ÷ all tasks × 100 |
| What happens if a project is renamed? | Nothing changes. Everything matches by project ID, and an ID never changes |
| What did the first review find? | 13 points. A reused name could expose private work. F05 concerns session housekeeping. F07 remains limited by SQLite availability |
| Can a saved activity be replaced? | Not in the portal, and migration 0014 also refuses the SQL command `INSERT OR REPLACE`. Two other commands, typed directly into the database file, still get around it. We name them as limitations (R04, R05) |
| Are all rules tested? | 476 tests pass. With 52 deliberate faults the tests noticed 45. Seven rules have no test of their own (R10) |
| Why is it not 100% finished? | Manual QA, BA decisions and an independent review of this version are still open |

## 6. Say only what is true

- The final run passed 476 tests.
- On a test project ending yesterday, show **Delayed** next to Active, first in the project list and then on the progress page. Set the end date to today to remove it. Restore yesterday and mark the project Completed last. The BA still needs to confirm D-12.
- "An independent review was done" is true for the first version only. The last review was made by the tool that had written most of the code.
- "QA approved it" is **not** true until Nusaiba has signed the template.
- "It runs every 15 minutes" is true only on a computer where the schedule is registered. Otherwise say "It is prepared to run every 15 minutes."
