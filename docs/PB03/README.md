# PB03 · Edit and add hours

Smart Time and Leave Assistance · Sprint 1 · High priority · Updated 2 January 2027

PB02 suggests work. In PB03 the employee decides what counts: confirm, correct or reject a suggestion, and add missing work by hand. This is only possible in the employee's own Draft week, or in a week that the manager returned (PB05).

## Status

| Area | State |
| --- | --- |
| Backlog criteria | All three are built, see the table below |
| Manual QA | **Nusaiba (QA)** manually tested all 16 [test cases](Test-Cases/QA-Test-Cases-PB-03-Confirm-or-add-hours.xlsx) for this feature. See the [Sprint 1 manual results](../README.md#manual-qa). [Browser run evidence](Evidence/README.md). [PR #23](https://github.com/smart-leave-time/New-Smart-Time/pull/23) fixed the duplicate save seen in the browser run (TC-13). |
| Automated tests | See the [regression test report](../Sprint-1-Review/Regression-Test-Report.md) |
| Questions for the BA | Decided or accepted on 2 January 2027. The portal allows at most 24 recorded hours a day and 168 a week. See [Remaining BA decisions](../Sprint-1-Review/Remaining-BA-Decisions.md) |

## The backlog criteria in the code

| *Product Backlog.xlsx*, PB-03 | Where it is |
| --- | --- |
| Employee can accept, edit, or reject suggestions | `decide` in `portal/entries.py` |
| Employee can add hours manually (date, project, hours) | `add_manual` in `portal/entries.py` |
| Only confirmed and manual hours count | `hours_breakdown` in `portal/entries.py` |

The weekly total is **opening hours + confirmed hours + manual hours**. Opening hours exist only on old weeks. Read [Recorded hours](03-Development/Recorded-Hours-Calculation.md) for the reason and the protection against double counting.

## Documents

| Folder | Contents |
| --- | --- |
| Business Analyst | [Requirements](01-Requirements/Requirements.md) · [BA proposals](01-Requirements/BA/01-Requirements-and-Rules.md) · [Worked example](01-Requirements/BA/02-Sample-Data.md) |
| Developer | [Recorded hours](03-Development/Recorded-Hours-Calculation.md) · [Known limitations](03-Development/Known-Limitations.md) · [Technical overview](03-Development/Technical-Overview.md) · [Business logic](03-Development/Business-Logic.md) · [Database design](02-Design/Database-Design.md) · [Data dictionary](03-Development/Data-Dictionary.md) · [Completion report of 15 December](04-Testing/Reports/Completion-Report.md) |
| QA | [QA instructions](04-Testing/QA-Handover/QA-README.md) · [Acceptance criteria](04-Testing/QA-Handover/Acceptance-Criteria.md) · [Test cases](Test-Cases/QA-Test-Cases-PB-03-Confirm-or-add-hours.xlsx) · [Evidence](Evidence/README.md) |
| Scrum Master | [Sprint tracker](01-Requirements/Scrum-Master/01-Sprint-Tracker.md) |
| Diagrams | [Use case, activity and sequence](Diagrams/) · [Wireframe](02-Design/BA/03-Wireframe.md) |
| Evidence | [Screenshots of Stage 05](04-Testing/Reports/Evidence/) |
| Archive | [Early analysis](../audits/PB03/Archive/Stage-01-Technical-Analysis.md), [first plan](../audits/PB03/Archive/Stage-01-Implementation-Plan.md), [database report](../audits/PB03/Archive/Stage-02-Database-Report.md) and the original templates |

Sending a week is PB-04. Approving or returning it is PB-05. Reports are not part of the MVP. Some documents of 15 December used other numbers, because the backlog changed later.

The reports and stage guides describe the version of 15 December 2026 with 178 tests.
