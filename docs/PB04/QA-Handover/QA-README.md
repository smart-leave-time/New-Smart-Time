# QA handover for Nusaiba

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

Start with [environment setup](Test-Environment-Setup.md). The candidate is `08a996e` plus the documentation commit. The sample accounts are fictional. Test sessions must remain isolated from the shared database.

[Manual workbook](../Manual-Testing.xlsx) · [Scenarios](Test-Scenarios.xlsx) · [Sign-off](QA-Sign-Off-Template.md)

1. Read [acceptance conditions](Acceptance-Criteria.md) and the [developer evidence](../Developer-Test-Report.md). Use the 8 scenario groups to organise execution and the 25 manual cases to record outcomes.
2. Confirm M01–M08 on a fresh fixture, then cover hardware, keyboard, interruptions and policy in M09–M15. Use M16–M25 with a developer for guarded write and failure tests. Execute corruption only through isolated test classes.
3. Record actual and expected results separately. File exceptions in the [defect template](Defect-Report-Template.xlsx). Include the build and evidence location and retest linked defects.
4. Leave failed and blocked items visible. A developer pass is not an acceptance signature. The project owner controls publication, Jira changes and merge.
