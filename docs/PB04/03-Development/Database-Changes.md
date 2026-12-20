# Migrations and safeguards

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

## Migration chain

| Migration | Role | Effect on PB04 |
| --- | --- | --- |
| 0001 initial | Accounts linked to profiles and the employee’s weekly timesheet. | Keep the original employee-week identity and status vocabulary. |
| 0002 SQLite integrity | Earlier profile and total checks on SQLite. | Role and precision guards remain active. |
| 0003 PB02 data | Sample calendar, Jira, schedules and dated suggestions. | No data feed change in PB04. |
| 0004 PB02 integrity | Source identities and links to the owned week. Supplies frozen guard helper. | Guard checks apply to low-level writes too. |
| 0005 PB03 storage | Opening hours, manual entries, final decisions and non-draft protections. | Preserve old totals and prevent changed entries after send. |
| 0006 PB11 projects | Separate project, environment, member and task tables. | Project planning remains separate from recorded hours. |
| 0007 PB04 submission | Separate event table, foreign keys, amount constraint and event-update trigger. | Applied before the corrective work. The original file remains byte-identical to the backup. |
| 0008 protect submissions | Marker for imported pending rows, validation of existing events and six additional guards. | Forward migration verified and applied. No parent rebuild or inferred event. |

## How 0007 and 0008 protect the records

| Trigger | Action | Regression |
| --- | --- | --- |
| pb04_submission_update | 0007 refuses edits to a send record. | T50 and T09 |
| pb04_sheet_update | Block any update when an event exists, including status, Monday, owner, amounts and timestamps. | T05 T14 T17 |
| pb04_sheet_delete | Block deleting an event-backed week directly. Protected foreign keys add ORM protection. | T05 |
| pb04_sheet_replace | Reject replacement inserts conflicting on ID, reference or employee-week. | T13 |
| pb04_sender_account | Refuse to move the sending profile to another user after submission. | T16 |
| pb04_submission_delete | Refuse to delete a history row. | T10 |
| pb04_submission_insert | Require a new, consistent pending week, matching owner, positive stored and computed total, matching time and no duplicate or marker. | T06 T08 T11 T12 |

The insert guard sums integer hundredths for confirmed final values and manual amounts, then adds the opening amount. That avoids a binary rounding comparison on SQLite. The transition time must equal the event time. A one-second allowance for SQLite's clock compared with Python prevents false rejections caused by Windows timer precision.

The migration checks existing event relationships first. An unbacked pending record is accepted only if its update predates 0007 or it matches a known imported sample by reference, employee, date and hours. Unknown cases stop the upgrade. The loader marks its newly created historical samples explicitly. No date, sender or submission is reconstructed.

## Deployment procedure for the project database

1. Verify the intended settings and file. Stop writes. Use SQLite’s backup API to a new private destination outside Git. Check integrity, foreign keys and row content on the copy.
2. On a disposable clone of that backup inspect `python manage.py showmigrations portal` and `python manage.py migrate --plan`. Test the forward upgrade and compare existing rows. If verification fails, preserve the diagnostic and investigate before continuing.
3. For a verified environment with the pending migration run `python manage.py migrate`. The development machine has already applied 0008. Run `python manage.py migrate --check`, `python manage.py check_records` and `python manage.py check`.
4. Preserve the backup. For an environment still running old code, coordinate the change with deployment. Do not reverse a shared database for testing.

## Observed evidence

Two disposable rehearsals retained the 34 original triggers and all existing portal rows, reversed 0008 to 0007, added a valid fixture under 0007 and verified a second upgrade. A mismatched event then stopped the migration and rolled it back. Reversing 0008 removes only its added guards and marker table. Never reverse 0007 on a database containing needed evidence.

The forward development migration preserved the data of all 13 original portal tables. It added three legacy markers, zero fabricated events and six guards for a total of 40 triggers. Existing Django migration, permission and content-type metadata changed as expected. See [rehearsal evidence](../04-Testing/Evidence/migration-verification.txt).
