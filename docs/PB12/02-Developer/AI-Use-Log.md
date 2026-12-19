# AI use log

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Owner: Sanjay, Developer · v2.0 · 19 December 2026

## 1. Tool

Claude Code with the model Claude Opus 5.5, used inside VS Code on Sanjay's computer.

## 2. What the AI did

| Stage | AI work | Human decision or check |
| --- | --- | --- |
| 00 to 05 | Read the project, wrote draft requirements, rules, sample data, diagrams and a design | Sanjay reviewed them at Checkpoint 01, changed the workflow and the data source, and approved D-02, D-03 and D-05 |
| 06 to 11 | Wrote models, migration, services, views, page, command and styles | Open: code review by Sanjay |
| 12 to 14 | Wrote and ran automated tests, browser checks, a fault check and a self-review | Open: independent review |
| 15 to 17 | Wrote the role documents, study guide and reports | Open: review by each role |
| 18 | Made local commits on the feature branch | Open: approval to push |

## 3. What the AI did not do

- It did not approve anything for the BA, QA or Scrum Master.
- It did not carry out manual QA tests and did not fill in test results for people.
- It did not write meeting records, feedback or signatures.
- It did not push, open a pull request, merge or change Jira.
- It did not register a scheduled task.
- It did not use real personal, GitHub, Jira or calendar data.

## 4. Mistakes found and corrected

| Mistake | How it was found | Correction |
| --- | --- | --- |
| The first design copied meetings and worklogs from PB02 | Sanjay's review at Checkpoint 01 | Links instead of copies |
| The first use case diagram collected activity when a page was opened | Sanjay's review at Checkpoint 01 | Schedule, command and button. Viewing only reads |
| Three faults in the first code version, CR-01 to CR-03 | Self-review and browser checks | Fixed and checked again. See [Implementation notes](Implementation-Notes.md) |

## 5. How the results were checked

Expected results of the 46 sample records were calculated by a separate script that uses no portal code. The portal was then run with the same steps. All counts, reasons and figures were equal.

This is a useful check, but the same AI tool wrote both. **It does not replace an independent review.**

## 6. Responsibility

The team is responsible for the submitted work. Sanjay should be able to explain every file before the demonstration. The [Technical study guide](Technical-Study-Guide.md) is written for this.

Follow the university's rules on naming AI tools in the submission.
