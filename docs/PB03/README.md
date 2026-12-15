# PB-03  /  Employee timesheet decisions

**Smart Time and Leave Assistance · Sprint 1 · Planning draft**

PB-02 suggests work. PB-03 lets the employee decide what counts as recorded time. No implementation, test result or approval is claimed here.

## Seven stages

| Stage | Lead | Work and evidence |
|---|---|---|
| 01 · Agree on scope | Warun | Review the rules, examples and diagrams. Record decisions D1–D5. Nusaiba reviews testability. |
| 02 · Prepare data storage | Sanjay | Inspect PB-01 and PB-02 models. Document fields, relationships and any migration. Check old records before and after. |
| 03 · Process suggestions | Sanjay | Implement and test confirm, edit and reject for the employee’s own draft. |
| 04 · Add work and calculate totals | Sanjay | Save manual entries, validate hours and verify recorded totals against the worked example. |
| 05 · Build the employee screen | Sanjay | Connect actions to My Timesheet. Show errors, decisions and updated totals on desktop and mobile. |
| 06 · Verify the feature | Sanjay and Nusaiba | Run developer checks, share the tested commit, then run independent QA. Record defects and retests separately. |
| 07 · Release and demonstrate | Miyashi and team | Review QA outcome, link the pull request, merge when accepted, verify main and update Jira. |

## How to use this pack

Each folder names its owner. Share the BA rules and examples with both developer and QA. Use one agreed version. Keep the planning files in docs/PB03 if the team adopts them. The diagrams use Mermaid in Markdown and can be viewed on GitHub. The printable overview contains text equivalents.

**Scope boundary** — Manager approval belongs to PB-04. Reporting belongs to PB-05. Submission is a separate decision in D5.
