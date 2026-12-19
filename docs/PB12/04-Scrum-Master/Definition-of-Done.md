# Definition of Done

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Miyashi, Scrum Master · v2.5 · 19 December 2026

> **PB12 remains open.** This is a developer assessment. The team owns acceptance.

| No. | Condition | State on 19 December 2026 |
| ---: | --- | --- |
| 1 | All three criteria are implemented | Yes, with sample data and the proposed AC03 rule. D-12 awaits BA confirmation. Known limits are in the [Final verification report](../Final-Verification-Report.md), section 7 |
| 2 | New code has automated tests | Yes, 120 PB12 and 5 PB11 isolation tests |
| 3 | All existing tests pass | Yes, 346 |
| 4 | Database upgrade tested and backed up | Partial. Tested 0011 through 0014 and rollback on copies. Take a new backup before any authorized live upgrade |
| 5 | The page works from 320 to 1366 px | Yes. Chrome and Edge both covered the Delayed layout |
| 6 | Access and privacy are tested | Yes, automatically. The review found two faults here (F01, F02). They are corrected and have tests |
| 7 | Documents for all roles exist and agree | **Partly.** Drafts exist and 29 points of the review are corrected. No role has reviewed them |
| 8 | Work is committed on a feature branch | Partial. Earlier work committed. Final patch uncommitted |
| 9 | BA confirms the open decisions and documents | **Open, Warun** |
| 10 | QA has done the manual checks and signed | **Open, Nusaiba** |
| 11 | Independent review | Partial. First version reviewed. Final changes still need independent sign-off |
| 12 | Branch is pushed, pull request approved and merged | **Open, needs Sanjay's approval** |
| 13 | The 15-minute schedule is registered, or the team agrees to show it by hand | **Open** |
| 14 | Jira MPMT-57 is updated | **Open, Miyashi** |

**5 of 14 conditions are met, 4 are partly met and 5 are open.**
