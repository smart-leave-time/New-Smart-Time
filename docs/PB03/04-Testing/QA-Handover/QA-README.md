# PB-03 · Independent QA handover

**Status · Pending execution and approval**

Smart Time and Leave Assistance · 15 December 2026 · Developer working tree over `30a95b3`

This pack contains test material. Obtain the matching source separately. A checkout of the base commit alone lacks the local implementation. Record the exact tested commit or snapshot, environment, browser, tester and clock before starting.

1. Read [setup](Test-Environment-Setup.md), [rules](Business-Rules.md), [requirements](Functional-Requirements.md) and [acceptance criteria](Acceptance-Criteria.md).
2. Use Sample-Data.xlsx to identify the correct isolated fixtures. Open Test-Scenarios.xlsx. Run P01–P07 in order. For subsequent rows use independent known states and follow the preconditions.
3. Compare with Expected-Results.xlsx. Enter actual observations, evidence references and status. Use Blocked if a fixture, policy decision or environment is unavailable. Preserve the initial state when investigating a failure.
4. Track failures in Defect-Report-Template.xlsx and link retests. Regression-Testing.xlsx repeats 29 of the same IDs for reruns. Avoid adding those to the 56 unique scenarios.
5. Complete [the decision form](QA-Sign-Off-Template.md) only after independent review. Developer checks cannot fill it.

Keep credentials, session tokens, databases and identifiable private records out of evidence. Use demo profiles only.
