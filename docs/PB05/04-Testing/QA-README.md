# PB05 QA handover

Independent human QA: **Pending**. Formal BA acceptance: **Pending**. The workbooks are runnable scenarios, not signed acceptance.

Start with [environment setup](Test-Environment-Setup.md), [acceptance criteria](../01-Requirements/Acceptance-Criteria.md), [access rules](../01-Requirements/Access-Rules.md) and [developer evidence](Developer-Test-Report.md). Test the exact implementation commit named in that report and record your tested commit before beginning.

[The test sheet](../Test-Cases/QA-Test-Cases-PB-05-Approve-or-return.xlsx) contains 25 cases with steps, test data and expected results. An automated browser run on 21 December 2026 filled in the results, see the [evidence](../Evidence/README.md). This is not a human pass. The earlier [32 human scenarios](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB05/04-Testing/Manual-Testing.xlsx) and [workflow scenarios](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB05/04-Testing/Test-Scenarios.xlsx) are in the Git history.

Run the full two-return workflow, direct URL and permission checks, stale/duplicate requests, reason limits, 168-hour replacement validation and migration recovery. Review all five requested viewport widths and retained history. Use `Defect-Report-Template.xlsx` for reproducible defects and `QA-Sign-Off-Template.md` only after real execution.

The source/original database must never be the QA database. No passwords, private database or secrets are supplied. Existing Sprint 1 BA decisions remain open; PB05 choices have user confirmation but no formal BA sign-off.
