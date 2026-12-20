# Sprint 1 diagram review

Open the [overview](Sprint-1-Use-Case.drawio) or a feature below in diagrams.net. Each feature has Use cases, Activity and Sequence tabs. The sequence shows one example. Original images are preserved in the adjacent Originals folders. AD means activity, SD sequence and UC use case.

Reviewed against main at 2f8f6fc and the Sprint 1 stories in Product Backlog.xlsx. These are editable reconstructions. They describe business behavior and selected interactions, not complete call traces or QA sign-off.

PB05 was updated on 20 December 2026 against implementation commit `a4550dd`. Its combined file now has six editable views, also supplied separately. Developer verification does not establish formal BA acceptance or independent QA sign-off.

| Feature | How to read the revised diagram |
|---|---|
| [PB01](../PB01/02-Design/PB01.drawio) | Employees see their own sheets. Managers see their team's pending sheets. Daily working hours stay in Sprint 1 for PB02. The proposal assigns leave data and eligibility checks to PB07 in Sprint 2, pending BA and Product Owner review. |
| [PB02](../PB02/02-Design/PB02.drawio) | Draft weeks refresh sample data. Overlaps and active Jira tasks without logs need user input. The source systems are simulated. |
| [PB03](../PB03/02-Design/PB03.drawio) | Reviewing suggestions is optional. Opening hours are carried forward in addition to confirmed and manual hours. See portal/entries.py. |
| [PB04](../PB04/02-Design/PB04.drawio) | The summary precedes the final send. An inconsistent total blocks submission. Warnings alone do not. |
| [PB05](../PB05/02-Design/PB05.drawio) | Implemented approval, return, owner correction and repeated resubmission, with immutable submission snapshots/reviews. Includes ER, status and UI views. Managers retain pending-only detail access. |
| [PB11](../PB11/02-Design/PB11.drawio) | EnvironmentForm uses type, name and URL. The assignment warning does not block saving. Jira task loading is separate from activity collection. |
| [PB12](../PB12/02-Design/PB12.drawio) | Viewing progress reads existing data. Collect activity is a separate action. Delayed uses the project end date and saved status, subject to BA confirmation. |

The upload contained only use cases for PB05 and PB12. Their activity and sequence pages were reconstructed; PB05 now also has implementation-specific ER, status and wireframe views. Original supplied images remain preserved.
