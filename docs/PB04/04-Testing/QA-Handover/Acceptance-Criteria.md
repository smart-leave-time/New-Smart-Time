# Acceptance checks

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

Acceptance source — [MPMT-10](https://surge-global-team.atlassian.net/browse/MPMT-10) and the PB04 rows in both product workbooks.

## AC01 · Send and lock

Given a signed-in employee with a consistent positive draft, when the employee checks the summary and confirms it, the same sheet must show Pending review. Its time and sender must be recorded. Editing, replay, reload and a new session must not alter it. Empty or inconsistent work stays unsubmitted. Confirm in M01–M05, M08 and M16–M25.

## AC02 · Correct manager list

Given an eligible draft, confirm it is absent from the manager queue. Once sent, verify it appears once with the correct amount and date. E01’s 4.25 adds to the existing 10.00. M02 cannot see or open the sheet. Confirm in M06, M07 and M13.

## Decision

The two checks passed developer verification. Record actual human evidence, open questions, scope exclusions and any retest results before recommending acceptance. No manager approve or return button is expected in this story.
