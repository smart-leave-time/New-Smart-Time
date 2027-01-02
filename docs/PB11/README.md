# PB11 · Project setup and assignments

Smart Time and Leave Assistance · Sprint 1 · High priority · Updated 2 January 2027

Managers create projects, link tools and assign employees and tasks. Employees see their active assignments on **My projects**.

## Status

| Area | State |
| --- | --- |
| Backlog criteria | All three are built, see the table below |
| Last corrections | 20 December 2026: an inactive member receives no new tasks, and Load Jira tasks needs the project ID as well as the name. **The BA decided this on 2 January 2027 (D1 to D3):** inactive members get no new tasks, existing tasks and history stay, and Jira tasks load only when the project ID and name both match. The approved wording of AC3, AC4 and AC10 is unchanged, see [the decisions](01-Requirements/Requirements.md#ba-decisions-d1-to-d3) |
| Manual QA | **Nusaiba (QA)** manually tested all 41 [test cases](Test-Cases/QA-Test-Cases-PB-11-Projects-and-assignment.xlsx) for this feature. See the [Sprint 1 manual results](../README.md#manual-qa). [Browser run evidence](Evidence/README.md). |
| Automated tests | See the [regression test report](../Sprint-1-Review/Regression-Test-Report.md) |
| Questions for the BA | D1 to D3 decided and the rest accepted for the MVP on 2 January 2027. See [Remaining BA decisions](../Sprint-1-Review/Remaining-BA-Decisions.md) |

## The backlog criteria in the code

| *Product Backlog.xlsx*, PB-11 | Where it is |
| --- | --- |
| Manager creates a project (unique ID, dates, hours, status) | `Project` in `portal/models.py`, `project_create` in `portal/views.py` |
| Links tools (GitHub, Jira, calendar, testing) for team access | `WorkEnvironment`. Employees open the links on My projects |
| Assigns employees (no duplicates; warns if overloaded) and sample tasks | `save_assignment`, `capacity_warning` and `load_jira_tasks` in `portal/projects.py` |

## How the records fit together

```mermaid
erDiagram
    ManagerProfile ||--o{ Project : manages
    Project ||--o{ WorkEnvironment : links
    Project ||--o{ ProjectAssignment : includes
    EmployeeProfile ||--o{ ProjectAssignment : receives
    Project ||--o{ ProjectTask : contains
    EmployeeProfile o|--o{ ProjectTask : handles
    Project {
        int id PK
        string project_id UK
        int manager_id FK
        string name
        string description
        string client
        string project_type
        decimal estimated_hours
        date start_date
        date end_date
        string status
        datetime created_at
        datetime updated_at
    }
```

The optional project estimate covers the whole project. Planned hours on an assignment cover one week. A manager can enter a project ID or let the portal generate one.

## Who can receive a task? (what the code does today)

| The employee is … | New task by hand | New task from Jira | Tasks they already have |
| --- | --- | --- | --- |
| An active member of the project | Yes | Yes | Stay |
| An inactive member | No, not offered in the list | Task is saved without an assignee | Stay, and can still be updated |
| Not a member | No | Task is saved without an assignee | – |

The form, the model and the database all check this rule.

**Load Jira tasks** adds task records. **Collect activity** in PB12 gathers progress data separately. A project can show **Delayed** even if every task is done, because the label uses the saved project status and end date.

## Documents

| Folder | Contents |
| --- | --- |
| Business Analyst | [Requirements and acceptance criteria](01-Requirements/Requirements.md) |
| Developer | [Data dictionary](03-Development/Data-Dictionary.md) · [Implementation notes](03-Development/Implementation-Notes.md) · [Test report](04-Testing/Developer-Test-Report.md) |
| Archive | [Review package of 17 December](../audits/PB11/Archive/2026-12-17/README.md) with BA diagrams, developer notes, QA workbooks and Scrum records |

The PB11 study guide of 16 December was removed from the repository with the other study materials (pull request 13). Its newest copy is in the local study archive. It said that Load Jira tasks connects a project “by name” and that the assignee only has to be on the team. Today the code needs the project ID and the name to match, and the assignee to be active. The BA decided this on 2 January 2027.

**Diagrams.** The current use case, activity and sequence diagrams are in [Diagrams](Diagrams/). An older team set is in the [archive](../audits/PB11/Archive/2026-12-17/README.md), where PB11 is still called PB011. It is older than the optional project fields and these corrections.
