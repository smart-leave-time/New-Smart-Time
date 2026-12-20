# Sprint 1 diagram review

Open the [overview](Sprint-1-Use-Case.drawio) or a feature below in diagrams.net. Each feature has Use cases, Activity and Sequence tabs. The sequence shows one example. Original images are preserved in the adjacent Originals folders. AD means activity, SD sequence and UC use case.

Reviewed against main at 2f8f6fc and the Sprint 1 stories in Product Backlog.xlsx. These are editable reconstructions. They describe business behavior and selected interactions, not complete call traces or QA sign-off.

| Feature | How to read the revised diagram |
|---|---|
| [PB01](../PB01/05-Diagrams/PB01.drawio) | Employees see their own sheets. Managers see their team's pending sheets. The original note about leave data is unverified. EmployeeWorkingHours exists, but job type, leave balances, rules and holidays were not found in portal/models.py. Confirm the PB01 scope with the BA. |
| [PB02](../PB02/05-Diagrams/PB02.drawio) | Draft weeks refresh sample data. Overlaps and active Jira tasks without logs need user input. The source systems are simulated. |
| [PB03](../PB03/05-Diagrams/PB03.drawio) | Reviewing suggestions is optional. Opening hours are carried forward in addition to confirmed and manual hours. See portal/entries.py. |
| [PB04](../PB04/05-Diagrams/PB04.drawio) | The summary precedes the final send. An inconsistent total blocks submission. Warnings alone do not. |
| [PB05](../PB05/05-Diagrams/PB05.drawio) | Proposed workflow from the backlog. Approval, return and resubmission were absent from the reviewed main routes. No application behavior was added. |
| [PB11](../PB11/05-Diagrams/PB11.drawio) | EnvironmentForm uses type, name and URL. The assignment warning does not block saving. Jira task loading is separate from activity collection. |
| [PB12](../PB12/05-Diagrams/PB12.drawio) | Viewing progress reads existing data. Collect activity is a separate action. Delayed uses the project end date and saved status, subject to BA confirmation. |

The upload contained only use cases for PB05 and PB12. Their activity and sequence pages are new. The Sprint 1 overview represents scope, including the planned PB05 work.
