# PB05 access rules

| Viewer | Own Draft | Own Pending | Own Needs correction | Own Approved | Other employees |
| --- | --- | --- | --- | --- | --- |
| Active employee | Existing PB03 edit/submit | Read only | Correct/resubmit only with a real return decision | Read only | Denied |
| Current reporting manager | Denied | Review latest real submission; legacy evidence gap is read-only | Denied | Denied | Only current direct reports' pending sheets |
| Former/wrong manager | Denied | Denied | Denied | Denied | Denied |
| Anonymous/inactive/no valid role | Sign-in or denial | Sign-in or denial | Sign-in or denial | Sign-in or denial | Denied |

Employees see their submission snapshots and reviewer identities. During a later Pending cycle, the current manager sees earlier cycles' original reviewers and reasons. A reporting change grants no ongoing access to the previous manager. Approved dashboard figures are authorized aggregates for the current team; they do not grant detail access to approved sheets.

All modifications recheck authorization in services. Missing and forbidden references use the same denial response. CSRF middleware protects forms. History is view-only in admin. Role decorators and visibility queries remain the entry points; hidden controls are not permission checks.
