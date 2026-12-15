# Acceptance checklist for independent review

These are expectations for verification. Record Pass, Fail, Blocked or Pending per scenario in the workbook.

| Criterion | Observable behaviour | Key IDs |
| --- | --- | --- |
| AC1 | Confirm stored hours once. No direct confirmation for missing hours. | P02, P09, P13 |
| AC2 | Explicitly confirm an edit, preserve source values, keep Friday separate, cancel safely. | P03, P08, P10, P45, P54 |
| AC3 | Rejected work remains visible and excluded, including unknown hours. | P04, P11, P12 |
| AC4 | Save a dated entry on an owned draft, even with no suggestions. | P05, P27, P43 |
| AC5 | Explain invalid input, keep attempted fields and leave stored rows unchanged. | P16–P26, P28–P30, P47 |
| AC6 | Preserve decisions through reload and account changes, recognise retries and distinct saves. | P06, P13–P15, P44, P51 |
| AC7 | Restrict writes and prevent cross-employee data disclosure. | P29, P31–P37, P55 |
| AC8 | Daily and weekly amounts include only eligible work and preserve older hours. | P01–P07, P38–P42, P52 |

For the sample, expect 0.00 → 0.50 → 3.00 → 3.00 → 4.25. Inspect both the recorded amount and the remaining suggestions. An unexecuted or blocked case gives no acceptance evidence. Review open decisions with the BA before a release recommendation.
