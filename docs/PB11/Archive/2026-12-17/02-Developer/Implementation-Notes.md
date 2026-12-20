# Implementation notes

**Smart Time and Leave Assistance** · PB011 · Project setup, work environments and assignment

Review owner — Developer / Sanjay · v1.0 · 17 December 2026 · AI draft pending role review

> Commit 6f1b73b adds project setup to the existing portal. A means added and M means modified relative to 920804c. Line numbers refer to main at 1fe2e22.

| File | Lines | Git | Responsibility |
| --- | --- | --- | --- |
| portal/admin.py | 46–91 | M | Register four models and inlines. Keep owner and code read-only on existing projects. |
| portal/forms.py | 109–199 | M | ProjectForm validates dates and name. EnvironmentForm, AssignmentForm and TaskForm use separate prefixes and scoped choices. |
| portal/management/commands/load_demo_data.py | 15–41, 114–146 | M | Seed four projects, four assignments and eight links using defaults on creation. |
| portal/migrations/0006_pb11_projects.py | 1–172 | A | Create four tables, constraints and eleven guard triggers. |
| portal/models.py | 105–111, 357–543 | M | ValidatedRecord, project and task choices, date and identity checks, links and team rules. |
| portal/permissions.py | 21–40 | M | Filter visible projects and resolve only a manager’s own code. |
| portal/projects.py | 16–96 | A | Compute next code, load and warnings. Save assignments and import local Jira rows. |
| portal/static/portal/portal.css | 516–557 | M | Status badges, warning styles, detail layouts and compact spacing at 680 px. |
| portal/templates/portal/access_denied.html | 1–10 | M | Allow a project denial message while retaining timesheet fallback. |
| portal/templates/portal/icon.html | 1–36 | M | Add navigation and tool icons. |
| portal/templates/portal/messages.html | 1–7 | A | Show status messages, warnings and errors with appropriate roles. |

## Screens, tests and request handling

| File | Lines | Git | Responsibility |
| --- | --- | --- | --- |
| portal/templates/portal/my_projects.html | 1–56 | A | Render employee cards, permitted links, personal tasks and empty states. |
| portal/templates/portal/project_add_form.html | 1–15 | A | Reusable expandable POST form with CSRF and field errors. |
| portal/templates/portal/project_detail.html | 1–136 | A | Show lock state, team load, link list, task counts, import and add controls. |
| portal/templates/portal/project_form.html | 1–31 | A | Create or edit fields, error summary and cancel destination. |
| portal/templates/portal/projects.html | 1–49 | A | Manager portfolio with dates, active team and task counts. |
| portal/templates/portal/workspace.html | 12–24 | M | Route Projects and My Projects to separate role views. |
| portal/test_pb03_data.py | 309–312 | M | Restore migration graph leaves after the older storage test. |
| portal/test_pb11_access.py | 1–140 | A | Check role, session, ownership, method and CSRF behaviour. |
| portal/test_pb11_models.py | 1–235 | A | Seed, validation, admin, storage guards and weekly load tests. |
| portal/test_pb11_views.py | 1–325 | A | Check HTTP forms, redirects, capacity, task import and employee visibility. |
| portal/urls.py | 25–45 | M | Map nine named routes, including three section endpoints. |
| portal/views.py | 257–466 | M | Resolve permissions, validate, save, queue messages and render or redirect. |

## Request paths and edge cases

| Route | Handler and behaviour |
| --- | --- |
| /manager/projects/ | project_list, lines 287–296. Distinct counts protect against multiplication when joining assignments and tasks. |
| /manager/projects/new/ | project_create, lines 299–324. Bind the owner from the session and attempt ID allocation up to three times for selected collisions. |
| /manager/projects/PR001/ | project_detail and project_page, lines 350–381. Attach load and task counters, omit forms when completed. |
| /manager/projects/PR001/edit/ | project_edit, lines 327–347. Use the existing instance and reject closed records. |
| /manager/projects/PR001/environments/, team/ or tasks/ | project_add, lines 384–429. Require POST, check ownership, choose a prefixed form, and use an atomic save. |
| /manager/projects/PR001/tasks/load-jira/ | project_load_jira, lines 432–450. Read a local snapshot, skip existing keys and return to Tasks. |
| /employee/projects/ | my_projects, lines 453–466. Use filtered Prefetch lists for one employee. |

## Authentication, validation and recovery

portal/forms.py lines 13–20 resolves the profile. portal/views.py lines 265–281 wraps project views with login_required and never_cache, distinguishes a role denial from an ownership denial, and omits record details. The section form reopens after invalid input. ValidationError or IntegrityError during a section write rolls back and redirects with feedback.

Edit and import catch ValidationError. They do not have the same retry handling as creation. Heavy concurrent requests, SQLite locking, incomplete schedules and reporting-line changes need targeted review. No live Calendar, GitHub or Jira integration is implied.

## Observed limits

Case-insensitive uniqueness fails for Café and CAFÉ. Both saved as PR005 and PR006.

Completed PR004 with no tasks invites the manager to add or load tasks although both actions are unavailable.

The save redirects to #team. At 1366 × 850 the warning starts 385 px above the viewport. The Team badge remains visible.
