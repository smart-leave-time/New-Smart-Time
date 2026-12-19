# Definition of Done

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Miyashi, Scrum Master · v2.3 · 19 December 2026

> **PB12 is not Done yet.** Automated checks pass on the corrected version. Version 2.0 of this list counted 8 of 14 conditions. After the independent review two of them are only partly met.

| No. | Condition | State on 19 December 2026 |
| ---: | --- | --- |
| 1 | All three criteria are implemented | Yes, with sample data. Known limits are in the [Final verification report](../Final-Verification-Report.md), section 7 |
| 2 | New code has automated tests | Yes, 113 new tests for PB12 and 3 for the correction in PB11 |
| 3 | All existing tests pass | Yes, 346 |
| 4 | The database change is tested and has a backup | **Partly.** 0011: yes. 0012 and 0013: tested on fresh copies together with the sample loader. The real database still needs a backup and the migrations, Sanjay |
| 5 | The page works from 320 to 1366 px | Yes, in Chrome |
| 6 | Access and privacy are tested | Yes, automatically. The review found two faults here (F01, F02). They are corrected and have tests |
| 7 | Documents for all roles exist and agree | **Partly.** Drafts exist and 29 points of the review are corrected. No role has reviewed them |
| 8 | Work is committed on a feature branch | Yes, locally |
| 9 | BA confirms the open decisions and documents | **Open, Warun** |
| 10 | QA has done the manual checks and signed | **Open, Nusaiba** |
| 11 | Another person or tool has reviewed the code independently | **Partly.** First version reviewed, 13 findings. The second review is prepared, not done |
| 12 | Branch is pushed, pull request approved and merged | **Open, needs Sanjay's approval** |
| 13 | The 15-minute schedule is registered, or the team agrees to show it by hand | **Open** |
| 14 | Jira MPMT-57 is updated | **Open, Miyashi** |

**6 of 14 conditions are met, 3 are partly met and 5 are open.** Only the team can close the other eight.
