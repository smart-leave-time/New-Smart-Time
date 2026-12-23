# Stage 07 handover and documentation review

## Pull request summary

PB-01 lets employees read their own timesheets and managers read only pending sheets from assigned employees. The review reconciled installation, roles, database constraints, route names, dashboard totals, error text and test evidence. Developer runs passed 57 tests on local source `7a9aa76`. Independent acceptance remains open. No portal or model changes are part of this documentation work.

## Findings resolved or recorded

| Supplied source | Finding and resolution |
| --- | --- |
| README and README-draft | Consolidated setup in the [root README](../../../README.md). The draft's proposed local key file is unused. The command takes no workbook argument. |
| Requirements, Access-Rules and QA materials | The current AC-05 uses **Invalid user ID or password.** Updated the Word report and QA-19 to QA-23. AC-04 responses are documented in [Traceability](../03-Development/Traceability.md). |
| Use-Case.pdf | Replaced the submitted-team label with pending team records and corrected its QA references. The activity and sequence diagrams agree with the read-only flow. No submission action is implemented. |
| Sample-Data.xlsx | Accounts, Timesheets and Expected access agree with the five demo profiles, four records and visibility matrix. Team and employee type are descriptive workbook columns. Manager links implement team membership. The loader copies fixed examples in code. |
| Earlier ER sketch and logical dictionary | Cardinalities match. Added exclusivity, nullable distinctions, actual SQLite columns, six triggers and deletion behaviour in the [physical dictionary](../03-Development/Data-Dictionary.md). An admin user can have zero profiles. |
| Historical PDFs | The Stage 02 guide is the retained copy. Its duplicate matched by SHA-256. The [short Stage 03 guide](../../audits/PB01/Archive/Stage-03-Guide.pdf) and the complete guide differ. Stages 02 through 06A are learning snapshots. Earlier test totals, branch states and setup examples describe their stage. Use the current README for setup. |
| Review packet | The Word report now separates local evidence from published state. [Implementation notes](../03-Development/Implementation-Notes.md) provide the source appendix requested by the [review prompt](../../audits/PB01/Archive/Local-review-prompt.txt). Viva contains the 20 practice questions. |

## Git and file inventory on 12 December 2026

The live feature branch `feature/pb01-centralized-system` pointed to `2dfc1e8`. Local `7a9aa76` was one commit ahead. The nine changes previously described as pending are in that local commit. The root README, project and app Python files, both portal migrations, management command, eleven templates, CSS, JavaScript, requirements and five test modules are tracked. No required implementation file was found missing.

At intake there were no tracked modifications. The eleven supplied files in this folder and an unrelated empty root file `git` were untracked. Stage 07 adds Implementation-Notes.md and updates the root README, use-case PDF and review materials. Keep the unrelated file out of the handover. Verify status again before publishing. No commit, push or merge was performed during documentation.

## Three-minute demonstration

1. Explain administrator provisioning and sign in as E01. Show TS01 and TS04 and the 8-hour total.
2. Open TS04, copy its URL, sign out and check Back. Sign in as M01. Show TS01 and TS02, two people and 10 pending hours.
3. Open the saved draft URL as M01. Expect HTTP 403. Return as E01 and check that both rows are unchanged.
4. Show the tested revision and [developer report](../04-Testing/Developer-Test-Report.md). For an empty-state demonstration use an isolated fixture. Leave the shared demo records unchanged.

## Team checklist and Jira draft

- [ ] Sanjay reviews the documentation changes and completes the personal decisions in AI-Use-Log.csv. Confirm lecturer disclosure expectations.
- [ ] Agree on one revision, publish it through the team process and record the full SHA and pull request link. Check for an existing request before opening another.
- [ ] Nusaiba installs the published revision in a fresh checkout and records the actual outcomes in [the test sheet](../Test-Cases/QA-Test-Cases-PB-01-Sign-in-and-dashboards.xlsx). Attach screenshots using fictional data only. Record open defects and retests.
- [ ] Warun confirms the seven acceptance criteria. Miyashi records the decision, build and evidence in Jira and coordinates the demonstration.

Suggested Jira update follows.

> PB-01 developer checks passed on local revision 7a9aa76. The final shared revision and independent browser results are pending. Attach the published commit, pull request, test report and manual evidence before closing the story.

## Sprint 1 fix, added December 2026: lockout demonstration

On a copy of the data: sign in as E01 with a wrong password five times. Each shows **Invalid user ID or password.** The sixth try, even with the correct password, shows **Too many failed sign-in attempts. Try again in 15 minutes.** Repeat with an ID that does not exist: the page is the same. Repeat at `/admin/login/` with a staff account. Candidate QA cases, not yet in the QA workbook: lock after five; correct password refused during a lock; same text for an unknown ID; sign-in works again after 15 minutes; a successful sign-in restarts the count; the admin page locks too; a non-staff account is still refused at the admin page.
