# Scrum Master  /  Sprint and release checklist

**Owner** — Miyashi · Suggested Jira flow — To Do → In Progress → Testing → Done.

| Stage | Owner | Evidence to link in Jira | Status |
|---|---|---|---|
| 01 | Warun | Agreed AC1–AC8 and D1–D5 decision log | Draft |
| 02 | Sanjay | Field mapping and migration review | Pending |
| 03 | Sanjay | Decision tests and commit | Pending |
| 04 | Sanjay | Manual entry and totals tests | Pending |
| 05 | Sanjay | Desktop and mobile demo | Pending |
| 06 | Nusaiba and Sanjay | Build ID, test reports and defect retests | Pending |
| 07 | Miyashi | QA decision, pull request, merge and main verification | Pending |

## Team review

At each stand-up record progress, next action, blocker, owner and target date. Track the submission decision as a dependency for PB-04.

## Demo and closure

Show the BA example from 0.00 to 4.25. Reload the page and show Friday JT01 remains unchanged. Review acceptance criteria, outstanding risks and QA outcome. Record the merged commit and verification result before closing the Jira item.

## Original sprint responsibilities

Use the [completion report](../../04-Testing/Reports/Completion-Report.md) to check what was implemented. The table below records the original plan for Sprint 1.

| Stage | Lead | Work and evidence |
|---|---|---|
| 01 · Agree on scope | Warun | Review the rules, examples and diagrams. Record decisions D1–D5. Nusaiba reviews testability. |
| 02 · Prepare data storage | Sanjay | Inspect PB-01 and PB-02 models. Document fields, relationships and any migration. Check old records before and after. |
| 03 · Process suggestions | Sanjay | Implement and test confirm, edit and reject for the employee’s own draft. |
| 04 · Add work and calculate totals | Sanjay | Save manual entries, validate hours and verify recorded totals against the worked example. |
| 05 · Build the employee screen | Sanjay | Connect actions to My Timesheet. Show errors, decisions and updated totals on desktop and mobile. |
| 06 · Verify the feature | Sanjay and Nusaiba | Run developer checks, share the tested commit, then run independent QA. Record defects and retests separately. |
| 07 · Release and demonstrate | Miyashi and team | Review QA outcome, link the pull request, merge when accepted, verify main and update Jira. |

Share the same version of the BA rules and examples with the developer and QA teams. GitHub can display the Mermaid diagrams in the Markdown files.

This section was moved here from the PB03 index page on 20 December 2026.
