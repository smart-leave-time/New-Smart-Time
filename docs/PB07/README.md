# PB-07 Leave Rule Check

Sprint 2 · [Jira MPMT-13](https://surge-global-team.atlassian.net/browse/MPMT-13) · built on PB-06

**Status:** provisional. The rules below are assumptions, not BA-approved.

## What it does

| Acceptance criterion | How it works |
| --- | --- |
| Store job type, balance, rules and holidays | New tables `LeaveAccount`, `LeaveRule`, `Holiday` and `LeaveCheck`. Staff edit the job type and balance in the admin pages. Rules and holidays are view-only there |
| Check entitlement, show balance and status | The check runs when the employee sends a request. **Leave** shows the balance, the days waiting for approval, the days available and every sent request with its status |
| Explain a refusal | A refused request shows every reason: low balance, holiday or non-working day, or the job type's limit |
| Valid requests stay pending, no deduction | A valid request becomes **Pending approval**. The check never changes the balance. PB-09 will deduct leave after approval |

If the job type, rule or balance is missing, nothing is guessed. The request stays **Pending validation** and says what is missing. The employee can select **Check again** later.

## Assumptions to confirm with the BA

1. Only the employee's working days count. Rest days and public holidays inside a request are free.
2. A request is refused as a holiday only when it has no working day at all.
3. Half a day uses 0.5 days.
4. Days in requests that wait for approval cannot be used a second time.
5. The limit of a job type applies to one request, not to a year.
6. The sample numbers are demo values from the PB-02 workbook, not company policy. H03 (15 January 2027) is not in the workbook. It was added because the workbook's two holidays have passed.

## Set up and try

Run `migrate`, `load_demo_data`, `load_pb02_data`, then `load_pb07_data`. The last command adds only missing values.

| Employee | Job type | Balance | Limit per request |
| --- | --- | --- | --- |
| E01 | Permanent | 8 days | 5 working days |
| E02 | Consultant | 3 days | 2 working days |
| E03 | Project-based | 5 days | 3 working days |

As E01, ask for one normal working day (Pending approval), for 15 January 2027 (refused, holiday) and for a range of more than five working days (refused, limit).

## Code and tests

`portal/leave_check.py` holds the rules. `portal/test_pb07_leave_check.py` and `portal/test_pb07_leave_data.py` hold the tests.
