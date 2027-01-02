# Project documentation

[Run the portal](../README.md) · [Overall use case](Overall-Diagrams/Sprint-1-Use-Case-High-Level.png) · [Diagram notes](Overall-Diagrams/README.md)

Updated 22 December 2026.

## Manual QA

**Nusaiba (QA) manually ran all 158 Sprint 1 test cases across seven features.**

| Tested by | Method | Cases run | Passed | Failed |
| --- | --- | ---: | ---: | ---: |
| Nusaiba | Manual testing | 158 | 157 | 1 |

The team confirmed these totals. The manual record does not identify the failed case or include formal sign-off. The [feature table](#the-features) links to the test sheets. Its pass counts and screenshots come from the [separate automated browser run](#browser-run-archive).

## Start here

| You want to … | Open |
| --- | --- |
| Know what works, what is open and what was corrected | [Sprint 1 review](Sprint-1-Review/Overall-Development-Review.md) |
| Check a backlog criterion against the code and the tests | [Requirements-Traceability.xlsx](Sprint-1-Review/Requirements-Traceability.xlsx) |
| See Sprint 1 baseline / PB05 results | [Baseline regression](Sprint-1-Review/Regression-Test-Report.md) · [PB05 developer report](PB05/04-Testing/Developer-Test-Report.md) |
| Host an online copy for QA | [PythonAnywhere QA environment](Deployment/PythonAnywhere-QA-Environment.md) |
| Decide the open business questions | [Remaining BA decisions](Sprint-1-Review/Remaining-BA-Decisions.md) |
| See how the diagrams and test cases compare with the code | [Consistency and review](Sprint-1-Review/Consistency-and-Review.md) |
| Trace a diagram or test sheet to its Jira attachment | [File manifest](Sprint-1-Review/File-Manifest.csv) |
| Find a file that was moved or removed | [File cleanup report](Sprint-1-Review/File-Cleanup-Report.md) |
| Judge the code quality | [Code quality review](Sprint-1-Review/Code-Quality-Review.md) |
| See how the documents were checked against the code | [Documentation consistency](Sprint-1-Review/Documentation-Consistency.md) |
| See the developer's own test evidence | [Developer self-testing](Sprint-1-Review/Developer-Self-Testing.xlsx) |
| Read the independent review of the six features | [Six-feature independent review](audits/Six-Feature-Independent-Review.md) |

## The features

Every feature folder has its current diagrams, test cases and evidence at the top.

| Feature | Jira | Diagrams | Test cases | Browser run passes | Browser evidence | More |
| --- | --- | --- | --- | ---: | --- | --- |
| [PB01](PB01/README.md) Sign-in and accounts | [MPMT-6](https://surge-global-team.atlassian.net/browse/MPMT-6) | [3 diagrams](PB01/Diagrams/) | [22 cases](PB01/Test-Cases/) | 22 of 22 | [26 screenshots](PB01/Evidence/README.md) | [Requirements](PB01/01-Requirements/) · [Code notes](PB01/03-Development/) · [Developer testing](PB01/04-Testing/) |
| [PB02](PB02/README.md) Timesheet suggestions | [MPMT-8](https://surge-global-team.atlassian.net/browse/MPMT-8) | [3 diagrams](PB02/Diagrams/) | [15 cases](PB02/Test-Cases/) | 15 of 15 | [16 screenshots](PB02/Evidence/README.md) | [Requirements](PB02/01-Requirements/) · [Code notes](PB02/03-Development/) · [Developer testing](PB02/04-Testing/) |
| [PB03](PB03/README.md) Edit and add hours | [MPMT-9](https://surge-global-team.atlassian.net/browse/MPMT-9) | [3 diagrams](PB03/Diagrams/) | [16 cases](PB03/Test-Cases/) | 15 of 16 | [19 screenshots](PB03/Evidence/README.md) | [Requirements](PB03/01-Requirements/) · [Code notes](PB03/03-Development/) · [Developer testing](PB03/04-Testing/) |
| [PB04](PB04/README.md) Submit timesheet | [MPMT-10](https://surge-global-team.atlassian.net/browse/MPMT-10) | [3 diagrams](PB04/Diagrams/) | [15 cases](PB04/Test-Cases/) | 15 of 15 | [20 screenshots](PB04/Evidence/README.md) | [Requirements](PB04/01-Requirements/) · [Code notes](PB04/03-Development/) · [Developer testing](PB04/04-Testing/) |
| [PB05](PB05/README.md) Timesheet approval and fixes | [MPMT-11](https://surge-global-team.atlassian.net/browse/MPMT-11) | [3 diagrams](PB05/Diagrams/) | [25 cases](PB05/Test-Cases/) | 25 of 25 | [31 screenshots](PB05/Evidence/README.md) | [Requirements](PB05/01-Requirements/) · [Code notes](PB05/03-Development/) · [Developer testing](PB05/04-Testing/) |
| [PB11](PB11/README.md) Project setup and assignments | [MPMT-56](https://surge-global-team.atlassian.net/browse/MPMT-56) | [3 diagrams](PB11/Diagrams/) | [41 cases](PB11/Test-Cases/) | 41 of 41 | [51 screenshots](PB11/Evidence/README.md) | [Requirements](PB11/01-Requirements/) · [Code notes](PB11/03-Development/) · [Developer testing](PB11/04-Testing/) |
| [PB12](PB12/README.md) Project progress tracking | [MPMT-57](https://surge-global-team.atlassian.net/browse/MPMT-57) | [3 diagrams](PB12/Diagrams/) | [24 cases](PB12/Test-Cases/) | 24 of 24 | [40 screenshots](PB12/Evidence/README.md) | [Requirements](PB12/01-Requirements/) · [Code notes](PB12/03-Development/) · [Developer testing](PB12/04-Testing/) |

The table links to the separate browser run. Formal QA sign-off and BA acceptance remain separate from test execution.

## Browser run archive

All 158 cases were run on 21 December 2026 in Google Chrome on a local test copy (code commit `5eebfa8`, sample data): **157 passed and 1 failed**. The screenshots and case-level outcomes come from this automated run (Claude AI).

**Browser run failure, PB03 / TC-13:** after a manual entry is saved, pressing the browser's Back button and selecting Save entry again stores the entry a second time (5.50 recorded hours instead of 4.25). A double click on Save entry stores it only once. See [the screenshot](PB03/Evidence/PB-03-TC-13a.jpg). [PR #23](https://github.com/smart-leave-time/New-Smart-Time/pull/23) fixed the duplicate save. A manual retest has yet to be documented.

## Proposed scope · awaiting review

[Product backlog](Planning/Product%20Backlog%20-%20Sprint%202%20Proposal.xlsx) · [Sprint backlog and Jira wording](Planning/Sprint-Backlog.md)

Warun, the Business Analyst, confirmed on 2 January 2027 that the leave data (job type, leave balance, leave rules and holidays) belongs to PB-07 in Sprint 2, not PB-01. The code for it is kept on the branch `feature/pb07-leave-data` and is not part of the Sprint 1 baseline. Daily working hours stay in Sprint 1 because PB-02 needs them.

[PB06 Request leave](PB06/README.md) has draft BA documents. They wait for the BA's answers and approval.

## How a feature folder is organised

| Folder | Contents |
| --- | --- |
| `Diagrams` | Current use case, activity and sequence diagram |
| `Test-Cases` | Test sheet with the actual outcome and the result of each case |
| `Evidence` | Screenshots, listed per test case in its README |
| `01-Requirements` | Requirements, business rules, stories, sample data. Some features keep the Scrum Master records here too |
| `02-Design` | ER diagrams, wireframes, database and technical design. PB01 and PB11 have none |
| `03-Development` | Data dictionary, implementation notes, architecture, limitations |
| `04-Testing` | Test plans, defects, developer reports with their own evidence, and empty sign-off forms |

## Reading the dates

Requirements, rules, data dictionaries and design documents describe the portal of today. Reports, evidence and the files under [audits](audits/) describe the day they were written. Their numbers and paths stay as they were, and some of them carry a dated note at the top. Older PDFs, command output and ZIPs can show earlier paths or test counts.

## Study materials

The study guides and viva guides were removed from the repository (pull request 13). The newest corrected copies are kept in a local study archive outside the repository, and they stay in the Git history before that change. Nothing else was removed with them.
