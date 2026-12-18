# Database design

**Smart Time and Leave Assistance** · PB011 · Project setup, work environments and assignment

Review owner — Developer / Sanjay · v1.0 · 17 December 2026 · AI draft pending role review

> Read ER-Diagram.pdf beside this document. Each model has an internal numeric id. Project.project_id is a human-readable code. A child project_id is the numeric foreign key to Project.id.

## Tables and cardinality

| Model and table | Relationships and deletion through Django |
| --- | --- |
| Project<br>portal_project | Each project has one protected manager. One manager can own zero or many projects. A project can have zero or many of each child. |
| WorkEnvironment<br>portal_workenvironment | Exactly one project for every link. Deleting a project through the ORM cascades to its links. |
| ProjectAssignment<br>portal_projectassignment | One project and one protected employee per row. This resolves many-to-many membership and stores role, hours and activity. ORM project deletion cascades. |
| ProjectTask<br>portal_projecttask | One project and zero or one protected employee per task. An employee can have many tasks. ORM project deletion cascades. |

ManagerProfile and EmployeeProfile each use a one-to-one account link. EmployeeProfile.manager is protected. EmployeeWorkingHours and JiraTaskActivity each have a required employee. The Jira project name is a text match. Neither assignments nor tasks reference a timesheet.

## Validation and integrity

| Layer | What it actually checks |
| --- | --- |
| Form | Name uniqueness via iexact, date order, type/name pair, valid link, permitted employee choices, task key, hours and role. |
| Model | ValidatedRecord.save calls full_clean. Project.clean preserves ID and manager and refuses updates after completion. Children check the saved project status. Team and assignee validation spans tables. |
| SQLite | Unique code and Lower(name) index. Check constraints for choices, nonblank strings, dates, URL prefix and planned hours including scale. Composite uniqueness on environment, member and task key. Triggers add cross-table checks. |

## Migration and operational limits

portal/migrations/0006_pb11_projects.py depends on 0005_pb03_storage. It creates four models, adds constraints and installs project_guards using the guard helper from 0004_pb02_integrity. No new project records are seeded by that migration. The command supplies them separately.

| Trigger family | Write protected | Boundary |
| --- | --- | --- |
| pb11_project_update | UPDATE when OLD.status is completed | An open project can become completed. |
| pb11_workenvironment_*, pb11_projectassignment_*, pb11_projecttask_* | INSERT and UPDATE where NEW.project_id belongs to a completed project | Six guards check the destination. They do not implement delete protection. |
| pb11_member_* | INSERT or UPDATE of an assignment | The employee’s manager must own the project. |
| pb11_assignee_* | INSERT or UPDATE of a task | A non-null assignee must have an assignment. Active status is not checked. |

## What the constraints do not guarantee

Deletion and reopening have no manager routes. The eleven PB-11 triggers have no DELETE event. PROTECT and CASCADE above describe Django’s deletion collector. Avoid assuming equivalent raw SQL actions. A change to an employee’s reporting line or removal of a membership warrants separate integrity review.

The public code is generated in the create view using next_project_id. The unique column alone cannot enforce the PR format or immutable ownership. The model and portal restrict changes. A bulk update may bypass model validation.

SQLite comparisons in this build allowed Café and CAFÉ as separate names. Preserve the business rule and resolve comparison consistency with BA review. The URL check in storage covers a prefix. Full URL validation belongs to Django.

## Verified migration state

showmigrations lists all six portal migrations as applied. The model dry run found no pending changes. The in-memory suite built its own schema. Recheck guard installation if a later SQLite table rebuild changes constraints.
