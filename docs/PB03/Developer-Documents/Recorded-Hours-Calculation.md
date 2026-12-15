# Recorded hours calculation

```text
weekly total = opening hours + sum(confirmed final hours) + sum(manual hours)
daily total  = confirmed final hours that day + manual hours that day
```

Use Decimal. Count each collection on its own. A join of two suggestions with three manual rows could produce six pairs and multiply time. Ignore rejected and unconfirmed durations. A PB-02 warning about known suggestions is independent of the recorded amount.

| E01, fresh draft | Mon | Tue | Week |
| --- | ---: | ---: | ---: |
| Start | 0.00 | 0.00 | 0.00 |
| Confirm MT01 | 0.50 | 0.00 | 0.50 |
| Correct Monday JT01 to 2.50 and confirm | 3.00 | 0.00 | 3.00 |
| Reject JT02 | 3.00 | 0.00 | 3.00 |
| Manual 1.25 | 3.00 | 1.25 | 4.25 |

For TS04, 2.00 earlier hours plus 1.25 on Tuesday gives 3.25. The week includes 2.00 without a day because no entry dates exist for those hours. Check the starting total before changing rows. On a mismatch the operation stops. After a valid change recompute inside the same transaction. PB-01 reads total_hours on both saved details and the dashboard. The dashboard also includes other visible weeks.
