# PB05 acceptance criteria

| Backlog criterion | Observable implementation and verification |
| --- | --- |
| AC1: manager approves or returns; return requires a reason | Authorized pending detail shows recorded entries/warnings and a confirmation form. Valid POST creates one immutable review, preserving entries. Blank, whitespace, invalid cycle and unauthorized requests fail. |
| AC2: returned sheet shows Needs correction; employee fixes and resends | Owner sees reasons and historical snapshots, may correct returned entries, then resubmit. Repeated cycles retain every earlier submission/review. Pending/approved records stay locked. |
| AC3: approved hours count toward the total | Separate Approved hours figures sum approved sheets once across all weeks for the owner/current team. Recorded and pending figures retain their existing meanings. |

Supporting security acceptance: CSRF, POST-only writes, role/ownership/current-manager checks, stale-cycle refusal, atomic writes, protected history and migration preservation. See [traceability](../03-Development/Requirements-Traceability.md).

Developer verification is evidence toward acceptance. Independent human QA and formal BA acceptance remain **Pending**.
