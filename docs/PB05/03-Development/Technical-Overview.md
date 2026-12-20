# PB05 technical overview

Django views render the existing portal templates; small services validate and save business actions. SQLite is still the only supported database. Application dependencies are unchanged.

- `reviews.py`: read history, identify review blockers, validate the manager/cycle, create a decision.
- `entries.py`: reuse PB03 calculations/forms; authorize returned corrections, sign correction forms, reopen decisions, update/remove manual entries and recalculate totals.
- `submission.py`: extend PB04's existing send flow to returned sheets and include latest submission ID in the signed summary.
- `models.py`: keep internal statuses; add one-to-one review and snapshot models; preserve original identities and locked records.
- `views.py`, `forms.py`, `urls.py`: manager decision POST, returned manual editor, shared history and separate approved totals.
- Portal templates/CSS: existing page layout with review form, correction actions, history and responsive entry lists.
- `admin.py`: submissions, snapshots and reviews are view-only.
- `check_records`: understand repeated cycles and verify historical snapshot totals without modifying data.

## Why triggers are needed

PB04 already uses SQLite guards because imports, bulk updates and REPLACE can bypass `Model.clean()`. Removing them would weaken integrity. PB05 deliberately replaces only the guards needed for returned editing/cycles, and adds history protection.

Inserting a submission automatically inserts its JSON entry snapshot. Inserting a review automatically updates the parent status and timestamp. SQLite treats each trigger and its originating statement as one operation; if any guard fails, neither half survives. Django also wraps each business action in `transaction.atomic()`.

`select_for_update()` is not relied upon for SQLite row locking. The existing PB11 `write_lock()` executes an UPDATE matching zero project rows before reading, obtaining SQLite's writer reservation without changing any project. Existing bounded retry helpers retry whole rolled-back operations on lock errors. No new framework, queue, repository layer or external service is introduced.
