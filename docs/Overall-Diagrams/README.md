# Sprint 1 diagrams

![High-level use case diagram of Sprint 1](Sprint-1-Use-Case-High-Level.png)

UC means use case, AD activity and SD sequence diagram. A name that ends in `-v2` is a corrected version of 21 December 2026. The Jira attachments use the same names.

| Feature | Use case | Activity | Sequence | How to read it |
| --- | --- | --- | --- | --- |
| [PB01](../PB01/README.md) | [UC](../PB01/Diagrams/Sprint-1-UC-PB-01-Sign-in.png) | [AD](../PB01/Diagrams/Sprint-1-AD-PB-01-Sign-in.png) | [SD](../PB01/Diagrams/Sprint-1-SD-PB-01-Sign-in.png) | Employees see their own sheets. Managers see their team's pending sheets. Daily working hours stay in Sprint 1 for PB02. Leave data is planned for PB07 in Sprint 2. |
| [PB02](../PB02/README.md) | [UC](../PB02/Diagrams/Sprint-1-UC-PB-02-Timesheet-suggestions.png) | [AD](../PB02/Diagrams/Sprint-1-AD-PB-02-Timesheet-suggestions-v2.png) | [SD](../PB02/Diagrams/Sprint-1-SD-PB-02-Timesheet-suggestions.png) | Draft weeks refresh sample data. Overlaps and active Jira tasks without logs need user input. The source systems are simulated. |
| [PB03](../PB03/README.md) | [UC](../PB03/Diagrams/Sprint-1-UC-PB-03-Confirm-or-add-hours.png) | [AD](../PB03/Diagrams/Sprint-1-AD-PB-03-Confirm-or-add-hours-v2.png) | [SD](../PB03/Diagrams/Sprint-1-SD-PB-03-Confirm-or-add-hours-v2.png) | Reviewing suggestions is optional. Opening hours are carried forward in addition to confirmed and manual hours. See portal/entries.py. |
| [PB04](../PB04/README.md) | [UC](../PB04/Diagrams/Sprint-1-UC-PB-04-Submit-timesheet.png) | [AD](../PB04/Diagrams/Sprint-1-AD-PB-04-Submit-timesheet-v2.png) | [SD](../PB04/Diagrams/Sprint-1-SD-PB-04-Submit-timesheet-v2.png) | The summary precedes the final send. An inconsistent total blocks submission. Warnings alone do not. |
| [PB05](../PB05/README.md) | [UC](../PB05/Diagrams/Sprint-1-UC-PB-05-Approve-or-return.png) | [AD](../PB05/Diagrams/Sprint-1-AD-PB-05-Approve-or-return.png) | [SD](../PB05/Diagrams/Sprint-1-SD-PB-05-Approve-or-return.png) | Approval, return, owner correction and repeated resubmission, with submission history. Managers open pending weeks only. |
| [PB11](../PB11/README.md) | [UC](../PB11/Diagrams/Sprint-1-UC-PB-11-Projects-and-assignment-v2.png) | [AD](../PB11/Diagrams/Sprint-1-AD-PB-11-Projects-and-assignment-v2.png) | [SD](../PB11/Diagrams/Sprint-1-SD-PB-11-Projects-and-assignment.png) | EnvironmentForm uses type, name and URL. The assignment warning does not block saving. Jira task loading is separate from activity collection. |
| [PB12](../PB12/README.md) | [UC](../PB12/Diagrams/Sprint-1-UC-PB-12-Activities-and-monitoring.png) | [AD](../PB12/Diagrams/Sprint-1-AD-PB-12-Activities-and-monitoring.png) | [SD](../PB12/Diagrams/Sprint-1-SD-PB-12-Activities-and-monitoring.png) | Viewing progress reads existing data. Collect activity is a separate action. Delayed uses the project end date and saved status (BA decision of 2 January 2027). |

More details are in [Consistency and review](../Sprint-1-Review/Consistency-and-Review.md). The older editable drawings were removed on 21 December 2026. They stay in the [Git history](https://github.com/smart-leave-time/New-Smart-Time/tree/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/Overall-Diagrams). They do not contain the corrections.

The three PB01 diagrams show the Sprint 1 sign-in. They do not yet show the lockout (Sprint 1 fix, added December 2026): a locked check before the password check, the recorded tries and a locked outcome.
