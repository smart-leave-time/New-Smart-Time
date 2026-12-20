# PB-11 · Project setup and assignments

Managers create projects, link tools and assign employees and tasks. Employees see their active assignments in **My projects**.

## Current references

- [Requirements and acceptance criteria](01-Requirements/Requirements.md)
- [Data dictionary](03-Development/Data-Dictionary.md)
- [Implementation notes](03-Development/Implementation-Notes.md)
- [Developer test report](04-Testing/Developer-Test-Report.md)
- [Study guide](05-Study-Materials/PB11-Study-Guide.pdf)
- [PB12 progress rules](../PB12/01-Requirements/Business-Rules.md)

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

The optional project estimate covers the whole project. Planned hours on an assignment cover one week. A manager can enter a project code or let the portal generate one.

**Load Jira tasks** adds task records. **Collect activity** in PB12 gathers progress data separately. A project can show **Delayed** even if every task is done, because the warning uses the saved project status and end date.

## Earlier role documents

The [17 December review package](../audits/PB11/Archive/2026-12-17/README.md) preserves the BA diagrams, developer notes, QA workbooks and Scrum records previously filed under PB011. The older ER diagram predates the optional project fields. Use the current data dictionary above for the schema. Historical findings and test counts describe the version reviewed at the time.
