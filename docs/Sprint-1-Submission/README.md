# Sprint 1 submission document index

21 December 2026 · Smart Time and Leave Assistance

This is the canonical submission **file set**, synchronized from the team's uploaded BA and QA packs and the matching Jira issues. For the actual implemented behavior read [Consistency and review](Consistency-and-Review.md) together with the drawings. Historic source files and earlier evidence under the feature folders and audits are retained; do not confuse them with this submission set. No implementation files, database, QA results, or Jira workflow status were changed by this documentation synchronization.

**Code baseline:** `5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d` (before this documentation-only commit). Jira is the authority for acceptance criteria and workflow states; the code is the authority for current as-built behavior. The BA and QA remain responsible for formal acceptance/sign-off.

| Feature | Jira story | Jira state at sync | Diagrams | Planned QA cases |
|---|---|---|---:|---:|
| [PB-11 – Project Setup & Assignments](PB11/) | [MPMT-56](https://surge-global-team.atlassian.net/browse/MPMT-56) | Done | 3 | 41 |
| [PB-12 – Project Progress Tracking](PB12/) | [MPMT-57](https://surge-global-team.atlassian.net/browse/MPMT-57) | Review/Testing | 3 | 24 |
| [PB-01 – Sign-in & Accounts](PB01/) | [MPMT-6](https://surge-global-team.atlassian.net/browse/MPMT-6) | Done | 3 | 22 |
| [PB-02 – Timesheet Suggestions](PB02/) | [MPMT-8](https://surge-global-team.atlassian.net/browse/MPMT-8) | Done | 3 | 15 |
| [PB-03 – Edit & Add Hours](PB03/) | [MPMT-9](https://surge-global-team.atlassian.net/browse/MPMT-9) | Done | 3 | 16 |
| [PB-04 – Submit Timesheet](PB04/) | [MPMT-10](https://surge-global-team.atlassian.net/browse/MPMT-10) | Done | 3 | 15 |
| [PB-05 – Timesheet Approval & Fixes](PB05/) | [MPMT-11](https://surge-global-team.atlassian.net/browse/MPMT-11) | Review/Testing | 3 | 25 |
| **Total** | | | **21** | **158** |

- [Overall high-level use case](Overall/Sprint-1-Use-Case-High-Level.png), attached to [MPMT-58](https://surge-global-team.atlassian.net/browse/MPMT-58).
- [File manifest](File-Manifest.csv): exact submission path, Jira attachment ID, original file name, byte size, and Git blob SHA for each of the 29 files.
- [Current implementation and acceptance notes](Consistency-and-Review.md): diagram clarifications, test coverage and unresolved decisions. This is a review addendum, not a replacement of the BA-owned editable UML sources or a completed QA report.

The seven files named `-v2.png` are exact copies of the revised diagrams in the supplied archive; their earlier versions remain attached in Jira for history. The other 14 individual diagrams and all seven spreadsheets match the original Jira attachments byte for byte. The overall use case was newly added to the submission issue. QA sheets intentionally preserve the original blank Actual outcome and Pass/fail fields: 158 planned cases, not 158 passed tests.

## Submission instructions

Use this folder for the diagram and QA deliverables. Use the [development documents](../README.md) and [application README](../../README.md) to run the existing application. Do not mark PB-05 or PB-12 Done, or claim recurring automation/live integrations/QA completion, without actual evidence and approval. Leave PB-06 to PB-10 for Sprint 2; daily working hours remain Sprint 1.
