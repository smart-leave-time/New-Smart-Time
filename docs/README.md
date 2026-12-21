# Project documentation

[Run the portal](../README.md) · [Overall use case](Overall-Diagrams/Sprint-1-Use-Case.drawio) · [Diagram notes](Overall-Diagrams/README.md)

Updated 21 December 2026.

**Sprint 1 submission:** [Canonical synchronized diagrams and QA workbooks](Sprint-1-Submission/README.md) · [Current consistency review](Sprint-1-Submission/Consistency-and-Review.md). Use these for the submission; earlier diagram discrepancy reports and editable designs describe historical baselines.

## Start here

| You want to … | Open |
| --- | --- |
| Know what works, what is open and what was corrected | [Sprint 1 review](Sprint-1-Review/Overall-Development-Review.md) |
| Check a backlog criterion against the code and the tests | [Requirements-Traceability.xlsx](Sprint-1-Review/Requirements-Traceability.xlsx) |
| See Sprint 1 baseline / PB05 results | [Baseline regression](Sprint-1-Review/Regression-Test-Report.md) · [PB05 developer report](PB05/04-Testing/Developer-Test-Report.md) |
| Host an online copy for QA | [PythonAnywhere QA environment](Deployment/PythonAnywhere-QA-Environment.md) |
| Decide the open business questions | [Remaining BA decisions](Sprint-1-Review/Remaining-BA-Decisions.md) |
| Know which diagrams are up to date | [Diagram discrepancies](Sprint-1-Review/Diagram-Discrepancies.md) |
| Find a file that was moved or removed | [File cleanup report](Sprint-1-Review/File-Cleanup-Report.md) |
| Judge the code quality | [Code quality review](Sprint-1-Review/Code-Quality-Review.md) |
| See how the documents were checked against the code | [Documentation consistency](Sprint-1-Review/Documentation-Consistency.md) |
| See the developer's own test evidence | [Developer self-testing](Sprint-1-Review/Developer-Self-Testing.xlsx) |
| Read the independent review of the six features | [Six-feature independent review](audits/Six-Feature-Independent-Review.md) |

## The features

| Feature | Scope | Requirements | Design | Development | Testing |
| --- | --- | --- | --- | --- | --- |
| [PB01](PB01/README.md) | Implemented | [Rules](PB01/01-Requirements/) | [Diagrams](PB01/02-Design/) | [Code notes](PB01/03-Development/) | [QA](PB01/04-Testing/) |
| [PB02](PB02/README.md) | Implemented | [Rules](PB02/01-Requirements/) | [Diagrams](PB02/02-Design/) | [Code notes](PB02/03-Development/) | [QA](PB02/04-Testing/) |
| [PB03](PB03/README.md) | Implemented | [Rules](PB03/01-Requirements/) | [Diagrams](PB03/02-Design/) | [Code notes](PB03/03-Development/) | [QA](PB03/04-Testing/) |
| [PB04](PB04/README.md) | Implemented | [Rules](PB04/01-Requirements/) | [Diagrams](PB04/02-Design/) | [Code notes](PB04/03-Development/) | [QA](PB04/04-Testing/) |
| [PB05](PB05/README.md) | Implemented; QA pending | [Rules](PB05/01-Requirements/) | [Diagrams](PB05/02-Design/) | [Code notes](PB05/03-Development/) | [QA](PB05/04-Testing/) |
| [PB11](PB11/README.md) | Implemented | [Rules](PB11/01-Requirements/) | [Diagrams](PB11/02-Design/) | [Code notes](PB11/03-Development/) | [QA](PB11/04-Testing/) |
| [PB12](PB12/README.md) | Implemented | [Rules](PB12/01-Requirements/) | [Diagrams](PB12/02-Design/) | [Code notes](PB12/03-Development/) | [QA](PB12/04-Testing/) |

"Implemented" means built and tested by the developer. It does not mean that the BA accepted it or that QA signed it off. Manual QA is still open for every feature.

## Proposed scope · awaiting review

[Product backlog](Planning/Product%20Backlog%20-%20Sprint%202%20Proposal.xlsx) · [Sprint backlog and Jira wording](Planning/Sprint-Backlog.md)

The proposal moves the leave data (job type, leave balance, leave rules and holidays) to PB-07 in Sprint 2. Until the BA and the Product Owner confirm this, the code for it is kept on the branch `feature/pb07-leave-data` and is not part of the Sprint 1 baseline. Daily working hours stay in Sprint 1 because PB-02 needs them.

## How a feature folder is organised

| Folder | Contents |
| --- | --- |
| `01-Requirements` | Requirements, business rules, stories, sample data. Some features keep the Scrum Master records here too |
| `02-Design` | Use case, activity, sequence and ER diagrams, wireframes, database design. `Originals/` holds the pictures the BA supplied |
| `03-Development` | Data dictionary, implementation notes, architecture, limitations |
| `04-Testing` | Test plans, checklists, defects, developer reports, sign-off forms and evidence |

## Reading the dates

Requirements, rules, data dictionaries and design documents describe the portal of today. Reports, evidence and the files under [audits](audits/) describe the day they were written. Their numbers and paths stay as they were, and some of them carry a dated note at the top. Older PDFs, command output and ZIPs can show earlier paths or test counts.

## Study materials

The study guides and viva guides were removed from the repository (pull request 13). The newest corrected copies are kept in a local study archive outside the repository, and they stay in the Git history before that change. Nothing else was removed with them.
