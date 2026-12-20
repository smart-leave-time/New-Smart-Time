# PB05 requirements traceability

| Requirements | Rules | Code | Developer test evidence |
| --- | --- | --- | --- |
| R01–R03, R10 | BR01–06, BR13, BR15, BR17–19 | reviews.py, views.py, permissions.py, ReviewDecisionForm, migration 0017 | ApprovalTests, ReviewPermissionTests, ReviewDatabaseTests, ConcurrentReviewTests |
| R04 | BR07–09 | review form/service/model/SQLite guard, review_history.html | ReturnAndCorrectionTests reason cases, ReviewDatabaseTests bulk reason/time cases |
| R05–R07 | BR10, BR12, BR14, BR20 | entries.py, PB03 forms, returned UI and manual editor | ReturnAndCorrectionTests, ReviewPermissionTests, ImportedStateTests |
| R08–R09 | BR11, BR13, BR16–20 | submission.py, snapshot/review triggers, history template | repeated-cycle and stale-form tests, five real SQLite race tests, PB05MigrationTests |
| R11 | BR14–15 | dashboard approved_hours query, approved detail information | approved-total and manager-reassignment tests, browser final approval checks |
| R12 | BR03, BR12, BR16 | review_problems, imported-state guards, diagnostic command | legacy visibility/refusal tests, ImportedStateTests, populated-copy verifier |

The existing PB01/PB02/PB03/PB04/PB11/PB12 tests remain in the full suite. Browser reports list actual check names and results; human test scenarios remain pending in the workbooks.
