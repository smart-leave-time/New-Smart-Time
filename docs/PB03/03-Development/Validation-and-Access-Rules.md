# Validation and access rules

| Condition | Employee portal result |
| --- | --- |
| Anonymous session | Redirect to sign-in on a normal request. CSRF middleware can reject an invalid POST first. |
| Manager or invalid role | No employee action. Managers retain the PB-01 pending-direct-report filter. |
| Missing, private or locked reference | 403. The URL never supplies the owner. |
| GET to a write URL | 405 for an authenticated account. |
| Missing CSRF token | 403. Both forms include the Django token. |
| Unknown duration | Direct confirmation fails. Edit to supply hours or reject. |
| Project | Required choice from the current employee’s own activities. No cross-employee names are added. |
| Hours | Required positive decimal, at most two fractional digits, five total digits, proposed weekly amount at most 168, amount for one day at most 24 (form, model and database). Existing nonnegative storage remains. |
| Work date | Required. Validate the local Monday through Sunday on both the server and the database. |
| Stale row or reviewed decision | Refuse the write. A source signature is an additional freshness check. |
| Correct a draft | Edit or delete a manual entry, or reopen a decision. The form carries a signed version of the week, so an outdated page changes nothing. |
| Duplicate UUID | Same saved values have one effect. Different values cause a conflict message. |
| Unexplained total difference | Stop and ask for review. Do not overwrite the saved amount. |

The database cannot see the logged-in browser user. Ownership starts at visible_timesheets. The suggestion query uses that sheet’s reverse relationship. Model validation, database constraints and triggers protect relationships even if some checks are bypassed. The read-only manager page never exposes entry controls.
