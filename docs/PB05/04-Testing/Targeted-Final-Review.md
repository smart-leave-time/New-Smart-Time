# PR #18 targeted final review

Reviewed the two requested integrity questions against PR head `7776e18`. No restructuring, main merge or original database update is part of this follow-up.

## Confirmed defects

1. **Incomplete resubmission:** migration 0017 allowed a direct UPDATE from a genuine returned sheet to Pending review without a new submission. The application normally saved both inside a transaction, but the database guard alone could leave the owner locked out with the previous returned event still latest. Both a status-only UPDATE and a status/timestamp UPDATE reproduced the gap.
2. **Inconsistent latest selection:** `latest_submission()` sorted by timestamp before ID, whereas model checks, correction tokens, history and SQLite guards used the greatest submission ID. A legitimate newer cycle with an earlier timestamp selected the old event, showed the wrong manager form and prevented the new submission being approved. Equal timestamps were also unnecessarily forbidden as duplicate identities.

The initial ten focused tests produced five failures and two errors. Three additional protection cases already passed; these are retained as regressions. See [before-fix output](Evidence/targeted-review-before.txt).

## Fix

- Added `0018_pb05_complete_resubmission`, depending on 0017. Historical migrations remain unchanged. No table, field, counter or dependency was added.
- A returned sheet's new submission is inserted first. Its existing snapshot trigger now changes the parent to Pending review using that exact unreviewed cycle, then captures its snapshot, within the same SQLite statement. Direct parent status updates without that event fail. A failed snapshot aborts the event and the status change together.
- The application and submission model accept that event-first returned path. The existing first-draft PB04 send transaction remains in place.
- The highest submission ID consistently identifies the latest cycle in the application and database. Timestamp uniqueness no longer substitutes for cycle identity. Repeated or backwards clock values are preserved; they do not select an older event. Existing pending-state, prior-return and uniqueness checks still prevent duplicate sends/decisions.
- The migration checks for already-damaged pending cycles whose latest event was reviewed. It refuses the migration without changing records, rather than fabricating a new submission or silently repairing the status.

Only three trigger definitions change. The total remains 74; PB11/PB12 protections remain unchanged. Reversing 0018 restores the exact 0017 definitions and preserves history, but also restores the defect, so use the patched migration for normal operation.

## Focused verification

- **65 tests passed in 32.624 seconds:** the ten new focused cases plus existing PB05 workflow/security/database and real competing-connection cases.
- **Four migration tests passed in 29.669 seconds:** two existing tests plus two new cases covering upgrade/history preservation, exact guard reversal, valid resubmission after upgrade and refusal of pre-existing incomplete cycles.
- Ten new cycle tests cover direct QuerySet/raw SQL writes; event/status/snapshot creation; snapshot-failure rollback; latest selection, manager detail/history and approval with older timestamps; equal timestamps; incorrect sender/amount; and older explicit cycle IDs.
- `check`, `makemigrations --check --dry-run`, isolated development `migrate`, `migrate --check` and `check_records` passed.
- The populated read-only-source copy upgraded through 0018, preserving all 262 existing rows across 26 tables, including 112 portal rows and all 33 PB11/PB12 trigger definitions. Safe reversal, reapplication, integrity and foreign-key checks passed. Source database hash is unchanged.

Evidence: [focused tests](Evidence/targeted-review-focused.txt), [migration tests](Evidence/targeted-0018-migrations.txt), [copy verification](Evidence/targeted-0018-copy.json), [system/migration checks](Evidence/targeted-0018-checks.txt).

## Final-commit regression procedure

The complete suite is run **after the final review commit is created**, with the commit ID recorded in its output. That exact commit is pushed to PR #18 only after it passes. The PR description and final review response record the actual final count, duration and SHA. This avoids creating another evidence commit after testing and leaving the final PR commit untested. The exact-commit full output is retained outside Git as `PB05-targeted-final-regression.txt` in the user's temporary directory.

The previous 563-test and browser reports describe the initial implementation commit and remain historical evidence. They are not claimed as a run of this correction.

## Remaining boundaries

- Legacy pending imports without real submission evidence remain intentionally unreviewable.
- Pre-existing incomplete cycles require operator review before migration; no repair or invented history is supplied.
- The first Draft-to-Pending transition retains PB04's application transaction; this change closes the requested returned-cycle gap. External SQL that drops guards or bypasses the supported workflow remains outside portal authorization.
- No UI redesign, new application dependency, Sprint 2 work or fresh browser verification is claimed. Independent human QA and formal BA acceptance remain pending.
- PR #18 must remain unmerged; the original database and backup must remain untouched.
