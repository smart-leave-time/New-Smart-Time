# Regression and repeatability

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

| Run | Start in Colombo | Passed | Seconds | Failures / errors / skips |
| --- | --- | --- | --- | --- |
| Before corrections | 2026-12-17 20:52:50 | 286 | 43.823 | 0 / 0 / 0 |
| Corrected run | 2026-12-17 21:01:08 | 314 | 38.428 | 0 / 0 / 0 |
| Repeat | 2026-12-17 21:01:50 | 314 | 38.522 | 0 / 0 / 0 |
| Committed application | 2026-12-18 07:30:36 | 314 | 43.508 | 0 / 0 / 0 |
| Final plain test | 2026-12-18 | 314 | 36.715 | 0 / 0 / 0 |

| Group | Baseline | Added | Passed | Failed |
| --- | --- | --- | --- | --- |
| PB01 | 57 | 0 | 57 | 0 |
| PB02 | 67 | 0 | 67 | 0 |
| PB03 | 54 | 0 | 54 | 0 |
| PB11 | 51 | 0 | 51 | 0 |
| Corrections | 33 | 0 | 33 | 0 |
| PB04 | 24 | 28 | 52 | 0 |
| Total | 286 | 28 | 314 | 0 |

Every baseline method was found in each corrected verbose run. The last plain test command also discovered and passed 314. Two test-maintenance edits were necessary. The old equality check named exactly six triggers by design. It now requires the same six names plus all three new parent guards. The concurrent-test cleanup now removes only its event fixture under a transaction that restores the deletion trigger before resetting the test state. Product code never drops that guard. No behavioural assertion was removed.

The 60 concurrency repetitions are four existing tests run 15 times and are excluded from the unique count. The separate automated browser exercise of two windows checked stale review and repeat submission. Actual simultaneous requests were also tested using two independent SQLite connections.

See the [command evidence](../Evidence/command-results.txt), [test list](../Evidence/automated-tests.txt) and [human QA scenarios](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB04/04-Testing/QA-Handover/Test-Scenarios.xlsx).
