# PB05 business logic

Draft → Pending review follows PB04's signed summary and readiness rules. A real pending submission can receive one Approved or Needs correction decision. A return unlocks only its owner's correction operations. Resubmission creates a new event/snapshot and locks the sheet again. Repeat until Approved; approval has no outgoing edit transition.

Recorded hours = opening hours + confirmed final suggestion hours + manual hours. Reopening a confirmed suggestion removes its old contribution before another explicit confirmation adds the replacement. Rejected/unconfirmed suggestions contribute zero. Manual corrections replace only their own current contribution. Earlier event totals and snapshots never recalculate.

Zero-hour, inconsistent or stale weeks cannot be sent. A week with a day above 24 recorded hours cannot be sent either, and a pending week with such a day cannot be approved; the manager can still return it. Missing schedule, short-week and daily capacity warnings retain PB04 behavior. A return itself does not change recorded hours. Managers see those entries/warnings before deciding.

Each decision uses the submitted event ID, not just the weekly reference. The current manager is queried again under the write lock. A previous manager loses access after reassignment, while historical reviews still identify their actual reviewer.

Approved hours are a separate sum of approved timesheets, once per row. Employees see all their own approved weeks; managers see all approved weeks for their current reporting team. Existing recorded totals still include their existing statuses; pending totals still mean awaiting review. Detail visibility remains pending-only for managers.
