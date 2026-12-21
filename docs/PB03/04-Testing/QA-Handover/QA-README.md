# PB-03 · Independent QA handover

**Status · Pending execution and approval**

Smart Time and Leave Assistance · 15 December 2026 · Developer working tree over `30a95b3`

This pack contains test material. Obtain the matching source separately. A checkout of the base commit alone lacks the local implementation. Record the exact tested commit or snapshot, environment, browser, tester and clock before starting.

1. Read [setup](Test-Environment-Setup.md), [rules](Business-Rules.md), [requirements](Functional-Requirements.md) and [acceptance criteria](Acceptance-Criteria.md).
2. Use Sample-Data.xlsx to identify the correct isolated fixtures. Open [the test sheet](../../Test-Cases/QA-Test-Cases-PB-03-Confirm-or-add-hours.xlsx). Run the 16 cases in order, after the PB-02 cases and on the same copy.
3. Compare with the Expected outcome column. Enter actual observations, evidence references and status. Use Blocked if a fixture, policy decision or environment is unavailable. Preserve the initial state when investigating a failure.
4. Track failures in Defect-Report-Template.xlsx and link retests.
5. Complete [the decision form](QA-Sign-Off-Template.md) only after independent review. Developer checks cannot fill it.

Keep credentials, session tokens, databases and identifiable private records out of evidence. Use demo profiles only.
