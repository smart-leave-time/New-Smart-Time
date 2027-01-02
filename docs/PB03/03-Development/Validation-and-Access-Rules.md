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
| Hours | Required positive decimal, at most two fractional digits, five total digits, at most 24 recorded hours a day and 168 a week. Confirmed and manual hours of one date count together. Opening hours have no date and count for the week only. The portal checks both limits when it saves. It checks the daily limit again when a week is sent and when it is approved; such a week can still be returned. The database has no daily rule. Existing nonnegative storage remains. |
| Work date | Required. Validate the local Monday through Sunday on both the server and the database. |
| Stale row or reviewed decision | Refuse the write. A source signature is an additional freshness check. |
| Duplicate UUID | Same saved values have one effect. Different values cause a conflict message. |
| Unexplained total difference | Stop and ask for review. Do not overwrite the saved amount. |

The database cannot see the logged-in browser user. Ownership starts at visible_timesheets. The suggestion query uses that sheet’s reverse relationship. Model validation, database constraints and triggers protect relationships even if some checks are bypassed. The read-only manager page never exposes entry controls.
