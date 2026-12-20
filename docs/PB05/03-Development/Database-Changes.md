# PB05 database changes and recovery

The targeted final review adds corrective migration **0018**, described below. The initial 0017 implementation and evidence are retained as history.

## Migration

`portal/migrations/0017_pb05_review_cycles.py` depends on `0016_pb12_linked_ids` and the configured auth model. No historical migration is changed and no old table is rebuilt. Existing `rejected` values are retained; only their display label becomes Needs correction.

New tables: `portal_timesheetreview` (one decision per submission) and `portal_submissionsnapshot` (one immutable JSON entry snapshot per submission). The existing submission primary key is the cycle ID; no duplicate version counter is necessary.

Nine PB02–PB04 guards are replaced to allow only genuine returned editing and legitimate resubmission. Existing submission update/delete, parent replacement/deletion, sender identity and opening-hour protections remain. Additional guards protect snapshot/review history, reviewer accounts and imported locked states. A draft cannot be promoted directly to Approved/Needs correction. Imported approved records cannot be updated, replaced or deleted. Imported pending records cannot be edited or decided without evidence. Historical records are not assigned fake submission events or reviewer identities.

The snapshot trigger builds ordered JSON from saved rows, including original suggestion evidence, final decisions, manual rows and opening hours. Decimal values are strings. Existing real PB04 events get separate snapshots of their still-locked entries, explicitly marked `captured_from_migration=True` with the capture time. Their original event rows are unchanged.

Database triggers count one review per submission, check current manager/status/cycle, validate reason/time/total, freeze history and apply the parent status atomically. Foreign keys and recursive triggers remain enabled on Django connections. PB11/PB12 trigger definitions remain unchanged.

## Verification and recovery

[Developer evidence](../04-Testing/Developer-Test-Report.md) records fresh installation, isolated historical-event upgrade, populated real-database-copy preservation, integrity checks and reversal. The source database was opened read-only for copying; it was never migrated.

Reversal to 0016 is allowed only while no new PB05 snapshots or reviews exist. Snapshots captured during migration may be dropped then because the original locked PB04 records remain intact. Once PB05 history exists, reversal raises `IrreversibleError` before removing any schema/history. Do not delete history or disable triggers to force reversal.

After separate approval to update an original database: stop the server and any writers; make a SQLite backup and verify it; use the final reviewed code in a clean checkout; test the exact backup with `scripts/verify_database_copy.py`; inspect `migrate --plan`; apply migrations only to the explicitly approved database; run `check`, `migrate --check`, `check_records`, integrity/foreign-key checks and compare the preserved rows. Keep the pre-upgrade code and backup together. If recovery is required, stop writers and restore the verified pre-PB05 backup with its matching code. Later work is not automatically replayed; preserve the failed database separately for review.

PB07's draft `0017_pb01_leave_data` stays separate. Before later integration, deliberately rebase/renumber its unmerged migration or add a reviewed merge dependency; verify both orders and trigger preservation. Matching numeric prefixes alone are not a migration dependency.

## 0018: complete returned resubmission

`0018_pb05_complete_resubmission` depends on 0017 and replaces only the parent-update, submission-insert and submission-capture trigger definitions. A returned submission INSERT advances the parent and captures the snapshot within one statement; direct status-only resubmission fails. The event ID identifies the cycle even when timestamps repeat or move backwards. No tables or fields change, and the total remains 74 triggers.

Before installing these guards, the migration refuses existing Pending sheets whose latest real event already has a review. No source data is repaired, deleted or fabricated. Back up and have an operator review any such pre-existing incomplete cycle. A clean or valid populated database upgrades without changing existing records. The copy verifier now targets 0018.

See the [targeted review and regression coverage](../04-Testing/Targeted-Final-Review.md). The original database is not migrated by this review.
