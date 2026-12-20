# PB05 QA handover

Independent human QA: **Pending**. Formal BA acceptance: **Pending**. The workbooks are runnable scenarios, not signed acceptance.

Start with [environment setup](Test-Environment-Setup.md), [acceptance criteria](../01-Requirements/Acceptance-Criteria.md), [access rules](../01-Requirements/Access-Rules.md) and [developer evidence](Developer-Test-Report.md). Test the exact implementation commit named in that report and record your tested commit before beginning.

`Test-Scenarios.xlsx` maps expected workflow/security results; `Manual-Testing.xlsx` contains 32 human scenarios with preconditions, accounts, steps and expected results. All human statuses start Pending. Developer browser coverage is identified separately in remarks; it is not marked as human Pass.

Run the full two-return workflow, direct URL and permission checks, stale/duplicate requests, reason limits, 168-hour replacement validation and migration recovery. Review all five requested viewport widths and retained history. Use `Defect-Report-Template.xlsx` for reproducible defects and `QA-Sign-Off-Template.md` only after real execution.

The source/original database must never be the QA database. No passwords, private database or secrets are supplied. Existing Sprint 1 BA decisions remain open; PB05 choices have user confirmation but no formal BA sign-off.
