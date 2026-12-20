# Recorded hours calculation

```text
weekly total = opening hours + sum(confirmed final hours) + sum(manual hours)
daily total  = confirmed final hours that day + manual hours that day
```

Each part has its own source:

| Part | What it is | Where it comes from |
| --- | --- | --- |
| Opening hours | One old number for the whole week, without days or projects | Copied once from a week that existed before PB-03 |
| Confirmed hours | Final hours of every confirmed suggestion | The employee pressed Confirm, or Edit and Save and confirm |
| Manual hours | Hours of every manual entry | The employee used Add work |

## Why do opening hours exist?

Before PB-03 a timesheet had only one number, the weekly total. Nothing said which work it was for. PB-03 started to calculate the total from entries. Without a special rule, every old week would have dropped to 0.00. Migration `0005_pb03_storage` therefore copied the old total once into `opening_hours`.

A week can have opening hours in only two ways:

1. The week was saved before migration 0005.
2. The week is one of the four sample weeks TS01 to TS04 of PB-01: 6.00, 4.00, 7.00 and 2.00 hours, 19.00 together.

**A week that is created with Load Week always starts with 0.00.** The test `test_a_new_week_never_starts_with_opening_hours` checks this.

## Can opening hours be counted twice?

- The total is calculated in one place, `hours_breakdown` in `portal/entries.py`. It adds the three parts once each.
- Every saved record belongs to exactly one part.
- The database refuses a later change of `opening_hours` (trigger `pb03_opening_update`). So a new total can never be copied into it again.
- Before every save the portal compares the stored total with the three parts. If they differ, nothing is saved.

One thing the portal **cannot** know: the old number may already contain the same meeting that now appears as a suggestion. Only the employee knows this. The week page therefore shows the old hours in their own sentence: “The weekly total also includes 2.00 h of earlier work without daily dates. Do not add or confirm that work again.” The page before sending shows them in their own line as well.

Opening hours are never deleted or changed. They are real historical records.

## Rules for the calculation

Use Decimal. Count each collection on its own. A join of two suggestions with three manual rows could produce six pairs and multiply time. Ignore rejected and unconfirmed durations. A PB-02 warning about known suggestions is independent of the recorded amount.

| E01, fresh draft | Mon | Tue | Week |
| --- | ---: | ---: | ---: |
| Start | 0.00 | 0.00 | 0.00 |
| Confirm MT01 | 0.50 | 0.00 | 0.50 |
| Correct Monday JT01 to 2.50 and confirm | 3.00 | 0.00 | 3.00 |
| Reject JT02 | 3.00 | 0.00 | 3.00 |
| Manual 1.25 | 3.00 | 1.25 | 4.25 |

For TS04, 2.00 earlier hours plus 1.25 on Tuesday gives 3.25. The week includes 2.00 without a day because no entry dates exist for those hours. Check the starting total before changing rows. On a mismatch the operation stops. After a valid change recompute inside the same transaction. PB-01 reads total_hours on both saved details and the dashboard. The dashboard also includes other visible weeks.
