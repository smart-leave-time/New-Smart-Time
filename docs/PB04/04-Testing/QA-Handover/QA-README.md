# QA handover for Nusaiba

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

Start with [environment setup](Test-Environment-Setup.md). The candidate is `08a996e` plus the documentation commit. The sample accounts are fictional. Test sessions must remain isolated from the shared database.

[Test cases](../../Test-Cases/QA-Test-Cases-PB-04-Submit-timesheet.xlsx) · [Evidence](../../Evidence/README.md) · [Sign-off](QA-Sign-Off-Template.md)

1. Read [acceptance conditions](Acceptance-Criteria.md) and the [developer evidence](../Developer-Test-Report.md). Use the 15 test cases to record outcomes.
2. Run the cases in order, after PB-02 and PB-03 and on the same copy. Then cover hardware, keyboard, interruptions and policy. The [25 manual cases of 18 December](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB04/04-Testing/Manual-Testing.xlsx) describe these; M16–M25 need a developer for guarded write and failure tests. Execute corruption only through isolated test classes.
3. Record actual and expected results separately. File exceptions in the [defect template](Defect-Report-Template.xlsx). Include the build and evidence location and retest linked defects.
4. Leave failed and blocked items visible. A developer pass is not an acceptance signature. The project owner controls publication, Jira changes and merge.
