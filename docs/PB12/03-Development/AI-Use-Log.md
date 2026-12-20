# AI use log

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Owner: Sanjay, Developer · v2.6 · 19 December 2026

## 1. Tool

Claude Code with the model Claude Opus 5.5, used inside VS Code on Sanjay's computer. A short part of the work after the review used the model Claude Fable 5.2. The independent review was made with another AI tool.

## 2. What the AI did

| Stage | AI work | Human decision or check |
| --- | --- | --- |
| 00 to 05 | Read the project, wrote draft requirements, rules, sample data, diagrams and a design | Sanjay reviewed them at Checkpoint 01, changed the workflow and the data source, and approved D-02, D-03 and D-05 |
| 06 to 11 | Wrote models, migration, services, views, page, command and styles | Open: code review by Sanjay |
| 12 to 14 | Wrote and ran automated tests, browser checks, a fault check and a self-review | Independent review by another AI tool, see the next row |
| After 18 | Corrected eight findings of that review and updated the documents | Sanjay ordered the review and decided what to fix and what to document. Sanjay approved the eight corrections on 19 December 2026 |
| After 18 | Corrected F10 and F11, checked migrations and sample loader on copies of the database, investigated a risk in PB11, prepared a second review | Sanjay ordered this. Open: approval of the result and of the change to the real database |
| After 18 | Repeated the checks with new scripts, as the author and not as an independent reviewer. Found N01 to N03. Corrected N03 and Load Jira tasks in PB11 | Sanjay decided on 19 December 2026: N01 and N02 are known limitations, correct N03 and PB11. Open: second independent review |
| After 18 | Reviewed commit `fcc0d4e` and reported R01 to R13. Not an independent review, because the same tool had written most of PB12 | Sanjay decided on 19 December 2026: fix R03 and R06 to R09, document R04, R05 and R10. Open: independent review |
| After 18 | Corrected these points with five tests, corrected the documents, and completed the sample records of the real database after a backup (R02) | Sanjay ordered each of these steps |
| 15 to 17 | Wrote the role documents, study guide and reports | Open: review by each role |
| 18 | Made commits on the feature branch and pushed the branch | Sanjay ordered the push on 19 December 2026. Open: pull request and merge |

## 3. What the AI did not do

- It did not approve anything for the BA, QA or Scrum Master.
- It did not carry out manual QA tests and did not fill in test results for people.
- It did not write meeting records, feedback or signatures.
- It did not open a pull request, merge or change Jira. It pushed only the feature branch, after Sanjay's instruction.
- It did not register a scheduled task.
- It did not use real personal, GitHub, Jira or calendar data.

## 4. Mistakes found and corrected

| Mistake | How it was found | Correction |
| --- | --- | --- |
| The first design copied meetings and worklogs from PB02 | Sanjay's review at Checkpoint 01 | Links instead of copies |
| The first use case diagram collected activity when a page was opened | Sanjay's review at Checkpoint 01 | Schedule, command and button. Viewing only reads |
| Eight faults in code and database rules, F01 to F04, F06, F08, F09 and F13 | Independent review | Fixed, each with a test that failed before |
| Documents claimed more than the tests proved, D01 to D29 | Independent review | Corrected. See the [Consistency report](../04-Testing/Documentation-Consistency-Report.md) |
| The sample loader gave project IDs without checking that the project is the same in this database | Check before changing the real database | ID and name must belong together |
| Two more weak points, F10 and F11, first documented only | Independent review | Fixed with a limit and migration 0013 |
| Five statements said that the database protects saved activity without exception | Re-check with `INSERT OR REPLACE` | Migration 0014 blocks this command |
| After migration 0014 some documents again promised complete protection | Review of `fcc0d4e` with `UPDATE OR REPLACE` | Corrected. R04 and R05 are known limitations |
| One unusable project name in a meeting or Jira record stopped the whole collection (R06) | Review of `fcc0d4e` | Fixed, with a test that failed before |
| "42 of 42 faults noticed" was true only for the chosen faults | Review with other faults | The new result is 45 of 52. The 7 gaps are named (R10) |
| An old PB11 message was not adapted when PB12 changed to project IDs | Re-check | Message corrected (N03) |
| One new test did not protect its rule | Fault check | Test corrected |
| Three faults in the first code version, CR-01 to CR-03 | Self-review and browser checks | Fixed and checked again. See [Implementation notes](Implementation-Notes.md) |

## 5. How the results were checked

Expected results of the 46 sample records were calculated by a separate script that uses no portal code. The portal was then run with the same steps. All counts, reasons and figures were equal.

The final Codex review reran the baseline, replayed historical cases and checked the corrected working tree on temporary copies. It also assisted with code, tests, browser automation and documentation. This is developer evidence. Independent sign-off and manual QA remain open.

A follow-up comparison with Product Backlog.xlsx found that the previous AC03 text omitted the Delayed label. Codex added and tested the project warning. D-12 awaits BA confirmation.

## 6. Responsibility

The team is responsible for the submitted work. Sanjay should be able to explain every file before the demonstration. The [Technical study guide](../05-Study-Materials/Technical-Study-Guide.md) is written for this.

Follow the university's rules on naming AI tools in the submission.
