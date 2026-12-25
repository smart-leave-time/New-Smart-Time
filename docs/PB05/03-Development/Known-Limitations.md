# PB05 known limitations and open acceptance

- Formal BA acceptance and independent human QA are pending; developer automation is not a substitute.
- Legacy pending sheets without a real submission stay visible but cannot be decided. No repair, override or invented event is supplied. Status-only returned imports cannot authorize editing.
- A migration-time snapshot is explicitly labeled as a later capture of locked PB04 data. Earlier unavailable timestamps/names are not invented.
- History preserves submitted versions, not every intermediate unsent correction. Manual rows removed during correction remain in earlier snapshots.
- Manager detail access remains pending-only, including after their own decision. The current team aggregate includes approved hours without granting detail access.
- Calendar/Jira integrations remain sample data. Existing unresolved Sprint 1 BA questions remain open; PB05 added no daily cap or ordinary draft editor. Both were added on 25 December 2026, see [PB03](../../PB03/01-Requirements/Requirements.md).
- SQLite supports one writer. Bounded retries and real competing-connection tests verify correctness, not production load capacity. Browser checks use headless Chrome/Edge; Firefox/Safari and independent accessibility review are unverified.
- An external program that disables foreign keys/recursive triggers or drops guards is outside the portal integrity boundary.
- PB07 stays draft and separate; its migration needs future reconciliation.
- No original database update and no main-branch merge are authorized by this delivery.
