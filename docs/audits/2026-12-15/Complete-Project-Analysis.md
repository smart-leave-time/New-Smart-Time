# Smart Time and Leave Assistance
## Complete project analysis and Sprint 1 team guide

**Review date** 15 December 2026, Asia/Colombo · **Checked-out commit** `f3c6e0d` · **Fetched main** `789deac` · **Audience** University project team

> **What the team can demonstrate today**
>
> An employee can sign in, open a private week, review sample Calendar and Jira activities, confirm or correct a suggestion, reject it, and add missing work. The saved weekly total follows those decisions. A manager can read pending sheets from direct reports. **There is no employee submission button and no manager decision screen.** The pending sheets in the demo were supplied as sample data.
>
> **PB-01, PB-02 and PB-03 are merged into GitHub main.** All 178 Django tests passed in this review. Independent QA and formal business acceptance are still unverified. The most important open decision is how an employee sends a draft to a manager.
>
> **Choose the right starting point for the demo.** E01's saved week of 7–13 December already has **10.25 recorded hours**. The exercise that ends at **4.25** starts on a separate, untouched draft. See [the two walkthroughs](#12-sample-data-and-demonstration).

### How to use this report

| If you need to… | Start here |
|---|---|
| Explain the solution and how it developed | [1. Project overview](#1-project-overview) · [2. Development history](#2-development-history) |
| Learn what each person can do | [3. Complete functionality](#3-complete-functionality) · [4. Employee functionality](#4-employee-functionality) · [5. Manager functionality](#5-manager-functionality) |
| Explain a calculation or investigate a warning | [6. Timesheet business logic](#6-timesheet-business-logic) |
| Trace a request through the code | [7. Database](#7-database) · [8. Frontend and backend](#8-frontend-and-backend) · [9. Security](#9-security) |
| Check the shared version and evidence | [10. Git and GitHub history](#10-git-and-github-history) · [11. Testing and verification](#11-testing-and-verification) |
| Rehearse or hand over the work | [12. Sample data and demonstration](#12-sample-data-and-demonstration) · [13. Documentation inventory](#13-documentation-inventory) |
| Decide what to finish | [14. Current project status](#14-current-project-status) · [15. Next development steps](#15-next-development-steps) |

**Evidence used.** I compared the current files, Git history and fetched branch tips with the Django settings, URL routes, templates, forms, services, models, migrations, tests and a read-only view of the local SQLite database. I also checked the requirements, handover reports, workbook status cells, file inventories and relevant diagram and study material. File links point to this working copy. Some local documentation paths differ from the merged version.

**How to read the findings.** “Verified” means directly supported by code, a command, saved data or a check in this review. “Previously reported” identifies earlier developer evidence. “Proposed” describes a requirement or recommendation that has not been established as accepted functionality. PB means product backlog item, BA means business analyst, QA means quality assurance, AC means acceptance criterion, and MVP means the first usable version.

## 1. Project overview

### Purpose and problem

Employees often have to reconstruct a week by looking through meetings and task logs. A meeting can be cancelled, a task can have no recorded duration, and two meetings can occupy the same time. Simply adding everything would overstate work. The portal puts possible work in one place, identifies its source and lets the employee decide what counts. It also limits who can see saved records.

| Problem | Current response | Example |
|---|---|---|
| People may see private work | Use one sign-in and check the viewer for every record | M01 can open E01's pending TS01 but cannot open E01's draft TS04. |
| People forget work | List eligible activities by date and allow manual additions | A Tuesday meeting and a separate manual task can both be recorded. |
| A duration is uncertain | Leave the hours blank and explain why | Two overlapping meetings require individual decisions. |
| Reloading can count work twice | Use unique keys, final decisions and a separate identifier for each manual save | A retry of the same 1.25-hour save contributes 1.25 once. |
| Old weeks already contain hours | Preserve the opening balance and add the new work | TS04 starts with 2.00 hours even though it has no dated entries. |

The name includes leave assistance. The current portal has no leave request, balance calculation, deduction, approval or holiday workflow. [PB-01 requirements](../../PB01/01-Requirements/Requirements.md) place leave management in Sprint 2. Workbook columns alone do not create application features.

### Technologies verified

| Technology | What it does here |
|---|---|
| Python 3.14.6 and Django 6.0.11 | Run the web application, forms, permissions, authentication, admin, database access, migrations and tests. |
| SQLite 3.50.4 | Stores application and Django records in one local `db.sqlite3`. Database constraints and 22 custom triggers guard data. |
| Django templates, HTML and inline SVG | Build the pages, forms, icons, messages and tables on the server. |
| CSS Grid, Flexbox and media queries | Adapt summaries, tables, daily totals and forms to different widths. |
| Plain JavaScript | Adds input visibility, loading feedback, repeat-click protection and browser history handling. No frontend build step was found. |
| `Decimal`, `datetime`, `zoneinfo` and UUIDs | Calculate decimal hours, determine local weeks, generate sheet references and distinguish manual saves. |
| `asgiref` 3.13.0, `sqlparse` 0.6.1 and `tzdata` 2026.6 | Support Django's application interfaces, SQL handling and time-zone data. The installed versions match [requirements.txt](../../../requirements.txt). |
| Git 2.56.1.windows.2 and GitHub | Track changes, feature branches and merges. Markdown, PDF, Office files, screenshots and ZIPs support handover. |
| Django test tools and Python unittest | Exercise models, views, template output, permissions, migrations, transactions and concurrency. Earlier reports also describe external Playwright browser checks. |

### Architecture

This is one Django project called `config` with one business application called `portal`. It returns complete HTML pages. No separate mobile app, public application API, background synchronisation service or live Calendar/Jira connection was found.

```text
Employee or manager browser
    GET reads a page                  POST requests an action
                    ↓
Django middleware and URL routing in config/ and portal/urls.py
                    ↓
portal/views.py → forms.py and permissions.py → allowed records
                    ↓
suggestions.py builds weekly suggestions     entries.py records decisions
                    ↓
models.py → Django database layer → SQLite tables, constraints and triggers
                    ↑
demo loaders supply users, sheets, meetings, tasks and schedules

Views return HTML through templates/portal/ or redirect to a saved page.
Staff with separate permissions can use Django admin.
```

A **GET** normally reads information. A **POST** sends a form for processing. A **transaction** saves a group of changes together or rolls them back together if a step fails. The **ORM** is Django's way of reading and writing database rows through Python objects. Browsers on the same server use the same database. Clones on different laptops have separate data unless the team deliberately connects them to one server.

### Complete project structure

The expandable tree lists every application, configuration, test and documentation file present before this report. `[M]` means a tracked file was modified locally. `[??]` means Git had not tracked the file. The tree includes local runtime folders but omits Git internals, installed third-party packages and compiled cache contents. Section 10 accounts for paths absent from disk.

<details>
<summary>Expand the full working folder tree</summary>

```text
New Smart Time/
  .git/  [generated contents omitted]
  .venv/  [generated contents omitted]
  .vscode/  [local, ignored]
    settings.json
  config/
    __pycache__/  [generated contents omitted]
    __init__.py
    asgi.py
    settings.py
    urls.py
    wsgi.py
  docs/
    PB01/
      Archive/
        Local-review-prompt.txt  [??]
        README-draft.md  [??]
        Stage-03-Guide.pdf  [??]
      Planning/
        Access-Rules.pdf  [??]
        Activity-Diagram.pdf  [??]
        Sequence-Diagram.pdf  [??]
        Use-Case.pdf  [??]
      Stage-07-Review/
        AI-Use-Log.csv
        Architecture-and-Technology.md
        Data-Dictionary.md
        Developer-Test-Report.md
        Implementation-Notes.md
        PB01-Stage-07-Report.docx
        QA-Checks.csv
        Review-and-demo.md  [M]
        Traceability.md
        Viva.md
      Study-Materials/
        00-Start-Here.pdf  [??]
        README.md  [??]
        Stage-02-Guide.pdf  [??]
        Stage-03-Complete-Guide.pdf  [??]
        Stage-04-Commands-and-Viva-Guide.pdf  [??]
        Stage-05-Dashboard-Study-Guide.pdf  [??]
        Stage-06A-Final-Review-Study-Guide.pdf  [??]
      PB01-Study-Materials.zip  [??]
      Requirements.md  [M]
      Sample-Data.xlsx
    PB02/
      Planning/
        PB02-Business-Rules.pdf  [??]
        PB02-UI-Wireframe.pdf  [??]
        PB02-UML.pdf  [??]
      Reports/
        Stage-05-Screenshots/
          empty-desktop.png  [??]
          invalid.png  [??]
          manager-saved.png  [??]
          no-js.png  [??]
          pending-desktop.png  [??]
          saved-mobile.png  [??]
          timesheet-1024.png  [??]
          timesheet-1366.png  [??]
          timesheet-1440.png  [??]
          timesheet-375.png  [??]
          timesheet-768.png  [??]
          unloaded.png  [??]
        Stage-06-Developer-Test-Report.md  [??]
      Study-Materials/
        Markdown/
          Stage-02-Database-Guide.md  [??]
          Stage-03-Week-Selection-Guide.md  [??]
          Stage-04-Suggestion-Generation-Guide.md  [??]
          Stage-05-UI-Report.md  [??]
        00-Start-Here.pdf  [??]
        README.md  [??]
        Stage-02-Database-Guide.pdf  [??]
        Stage-03-Week-Selection-Guide.pdf  [??]
        Stage-04-Suggestion-Generation-Guide.pdf  [??]
        Stage-05-UI-Report.pdf  [??]
      PB02-Sample-Data.xlsx
      PB02-Study-Materials.zip  [??]
      Requirements.md  [M]
    PB03/
      Archive/
        Developer/
          01-Technical-Plan.md  [??]
          02-Test-Report.md  [??]
        QA/
          01-Test-Cases.md  [??]
          02-Run-Log-and-Sign-Off.md  [??]
        Stage-01-Implementation-Plan.md  [??]
        Stage-01-Technical-Analysis.md  [??]
        Stage-02-Database-Report.md  [??]
      Developer-Documents/
        AI-Use-Log.md
        Architecture-and-Technology.md
        Business-Logic.md
        Data-Dictionary.md
        Database-Design.md
        Demo-and-Viva-Guide.md
        Developer-Test-Report.md
        Git-Version-History.md
        Implementation-Notes.md
        Known-Limitations.md
        Recorded-Hours-Calculation.md
        Requirements-Traceability.md
        Technical-Overview.md
        Validation-and-Access-Rules.md
      Planning/
        BA/
          01-Requirements-and-Rules.md  [??]
          02-Sample-Data.md  [??]
          03-Wireframe.md  [??]
          04-Diagrams.md  [??]
        Scrum-Master/
          01-Sprint-Tracker.md  [??]
      QA-Handover/
        Acceptance-Criteria.md
        Business-Rules.md
        Defect-Report-Template.xlsx
        Expected-Results.xlsx
        Functional-Requirements.md
        QA-README.md
        QA-Sign-Off-Template.md
        Regression-Testing.xlsx
        Sample-Data.xlsx
        Test-Environment-Setup.md
        Test-Scenarios.xlsx
      Reports/
        Evidence/
          after1366.png  [??]
          before1366.png  [??]
          invalid375.png  [??]
        Handovers/
          PB03-Developer-Documents.zip  [??]
          PB03-QA-Handover.zip  [??]
        Completion-Report.md  [??]
        Development-Progress.md  [??]
        Stage-06-Developer-Test-Report.md  [??]
        Stage-06-Manual-Testing.xlsx  [??]
      Study-Materials/
        Markdown/
          Stage-01-Preparation-Guide.md  [??]
          Stage-02-Database-Guide.md  [??]
          Stage-03-Suggestion-Decisions-Guide.md  [??]
          Stage-04-Manual-Entries-Guide.md  [??]
          Stage-05-Frontend-Integration-Guide.md  [??]
          Stage-06-Testing-Guide.md  [??]
          Stage-07-Final-Study-Guide.md  [??]
        00-Start-Here.pdf  [??]
        README.md  [??]
        Stage-01-Preparation-Guide.pdf  [??]
        Stage-02-Database-Guide.pdf  [??]
        Stage-03-Suggestion-Decisions-Guide.pdf  [??]
        Stage-04-Manual-Entries-Guide.pdf  [??]
        Stage-05-Frontend-Integration-Guide.pdf  [??]
        Stage-06-Testing-Guide.pdf  [??]
        Stage-07-Final-Study-Guide.pdf  [??]
      PB03-Study-Materials.zip  [??]
      README.md  [M]
      Requirements.md  [M]
    PB01-PB03-Study-Materials.zip  [??]
    README.md  [??]
  portal/
    __pycache__/  [generated contents omitted]
    management/
      __pycache__/  [generated contents omitted]
      commands/
        __pycache__/  [generated contents omitted]
        __init__.py
        load_demo_data.py
        load_pb02_data.py
      __init__.py
    migrations/
      __pycache__/  [generated contents omitted]
      0001_initial.py
      0002_sqlite_integrity.py
      0003_pb02_data.py
      0004_pb02_integrity.py
      0005_pb03_storage.py
      __init__.py
    static/
      portal/
        portal.css
        portal.js
    templates/
      portal/
        access_denied.html
        back.html
        base.html
        brand.html
        dashboard.html
        entry_form.html
        icon.html
        metric.html
        my_timesheet.html
        recorded_work.html
        sign_in.html
        status.html
        suggestions.html
        timesheet_detail.html
        workspace.html
    __init__.py
    admin.py
    apps.py
    entries.py
    forms.py
    models.py
    pb02_data.json
    permissions.py
    suggestions.py
    test_acceptance.py
    test_access.py
    test_auth.py
    test_dashboard.py
    test_pb02_data.py
    test_pb02_regression.py
    test_pb02_suggestions.py
    test_pb02_ui.py
    test_pb02_week.py
    test_pb03_data.py
    test_pb03_decisions.py
    test_pb03_manual.py
    test_pb03_ui.py
    test_pb03_workflow.py
    tests.py
    urls.py
    views.py
  .gitattributes
  .gitignore
  db.sqlite3  [local, ignored]
  manage.py
  README.md
  requirements.txt
```

</details>

[manage.py](../../../manage.py) is the command entry point. [config/settings.py](../../../config/settings.py) selects the database, middleware, templates, time and installed applications. `asgi.py` and `wsgi.py` expose server entry points. `portal/apps.py` registers the application. `__init__.py` marks Python packages. `.gitignore` excludes local databases, environment files, the virtual environment, caches, logs and editor files. `.gitattributes` treats PDFs as binary.

## 2. Development history

### From setup to the current build

The first visible commit is on 12 December 2026. No earlier design date or work outside this history can be established from this repository. Stage numbers come from the project material. A stage may span several commits, and several stages may share one commit.

| Date in Colombo | Stage | Evidence and outcome |
|---|---|---|
| 12 Dec | Initial setup | `ffc289a` created the Django project, portal skeleton, command entry point, ignored-file rules and dependency list. The original tree had 15 files. |
| 12 Dec | PB-01 stages 01–02 | Project setup and the first access requirements led to accounts, one manager per employee, weekly sheets, admin, the first two migrations, demo data and model tests. |
| 12 Dec | PB-01 stage 03 | One sign-in page, session login/logout and role routing. PR #1 merged this early part. |
| 12 Dec | PB-01 stages 04–05 | Added record-level access checks, detail and denial pages, responsive dashboards and totals. |
| 12 Dec | PB-01 stages 06/06A–07 | Added acceptance tests, refined sign-in, recorded developer checks and prepared review material. PR #2 merged the later work. |
| 12 Dec | PB-02 stages 01–03 | Added proposed rules, sample workbook, wireframe and UML. Added source and suggestion storage, loader, employee week preview and automatic draft creation. |
| 14 Dec | PB-02 stage 04 | Added meeting and task selection, duration calculations, overlap detection, refresh and capacity warnings. |
| 15 Dec | PB-02 stages 05–07 | Added the responsive weekly table, screenshots, regression tests and Stage 06 report. PR #3 merged the implementation. The separate Stage 07 pack is visible in a local stash. |
| 15 Dec | PB-03 stage 01 | Captured the employee story, proposed BA decisions, technical analysis, implementation plan and initial QA and Scrum documents. |
| 15 Dec | PB-03 stage 02 | Added opening balances, original versus final values, manual entries, checks, upgrade protection and 17 storage tests. |
| 15 Dec | PB-03 stages 03–05 | Connected confirm, edit, reject and manual saves to a weekly calculation, history and responsive forms. |
| 15 Dec | PB-03 stages 06–07 | Added workflow and concurrency coverage, fixed a lock-related save failure, documented verification and packaged handovers. Stages 02–07 are together in `f3c6e0d`. PR #4 merged them. |
| Review snapshot | Local documentation work | Planning, reports, archives and study packs have been reorganised locally. These changes are still outside the fetched main tree. |
| No dated implementation found | PB-04 and PB-05 | PB-03 materials name manager approval and reporting. The repository contains supporting data and read-only summaries, with no separate implementation of either story. |

The first version answered “Who may see this sheet?” PB-02 added “What work might belong here?” PB-03 added “Which work should count?” The next unresolved question is “How does the employee send the finished draft for review?” See [the commit timeline](#10-git-and-github-history) for the exact changes.

## 3. Complete functionality

The tables below connect the visible features to their purpose, users, server behaviour and stored information. Sections 4–6 show the controls and calculations in detail.

### Accounts, access and setup

| Feature and purpose | Who uses it and how | What Django reads or saves | Practical example |
|---|---|---|---|
| Provision accounts so each person has one identity | Authorised staff use `/admin/` to create a user, then link a manager or employee profile. Create the manager before assigning staff. | Stores the Django user, role-specific ID, unique user link and required employee-to-manager link. The existing profile's ID and user are read-only in admin. | Assign E02 to M01. M01 can then see E02's pending records. |
| Prepare repeatable examples | A developer can run `load_demo_data` on a dedicated setup database. | An atomic import creates missing accounts, profiles and TS01–TS04. A new account has no usable sign-in password until provisioned. The command checks account links, skips existing sheet IDs and stops on conflicting weeks. | On an empty setup the reported 9 counts five profiles and four sheets. Five user records are created separately. |
| Supply sample activity without external accounts | A developer can run `load_pb02_data` after the profiles exist. | Reads [pb02_data.json](../../../portal/pb02_data.json), verifies required employees, inserts missing records by unique key and keeps existing values. Both loaders use transactions. | 12 meetings, 11 daily Jira rows and 21 schedule rows are available. Changing the workbook alone has no effect. |
| Start a role-specific session | Employee or manager enters a User ID and password, then selects **Sign in**. | Django authenticates the account, checks active status and exactly one portal profile, records the session and normally updates the user's last login. | E01 reaches the employee dashboard. M01 reaches the manager dashboard. |
| Protect personal information | Open a dashboard or a saved link. The system checks the viewer again. | Filters sheets by owner or by manager assignment and pending status. A read does not alter work records. | A manager cannot use a copied TS04 address to see the draft. |
| End access on a shared device | A signed-in user selects **Sign out**. | Django clears the session and redirects to sign-in. Saved sheets and decisions remain. | Signing back in as E02 gives E02's records even if the previous viewer was E01. |

### Review and entry features

| Feature and purpose | Who uses it and how | Backend and database result | Practical example |
|---|---|---|---|
| Personal overview | Employees open **Dashboard** to see recorded time and statuses. | Reads all owned sheets, orders newest week first and totals the stored hours. | E01 currently sees six sheets and 18.25 hours. |
| Pending overview | Managers open **Dashboard** to identify work waiting for them. | Counts visible sheets, their saved hours and distinct owners. | M01 sees two sheets, two employees, 10.00 hours. |
| Saved summary | Either role selects **View details** within its access rights. | Reads one allowed sheet plus its employee and user. Displays identity, week, total, status and dates. | TS01 shows 6.00 hours for E01. No editing takes place. |
| Find the right week | Employee uses **My Timesheet**, the date field and week arrows. | Calculates Monday and Sunday and looks up the current user's sheet. Date previews do not create rows. | Choosing 10 December refers to 7–13 December. |
| Load or reuse a draft | Employee selects **Load Week**. | Finds the existing employee/week or stores one new Draft with a generated reference and zero balance. Only drafts refresh suggestions. | Selecting another day in the same week returns the same reference. |
| Recall meetings | Employee loads the week and checks Calendar rows. | Reads accepted, finished meetings. Stores a source reference, activity, project, date, estimated duration or conflict and initial review state. | MT01 gives a 0.50-hour estimate. |
| Recall task work | Employee checks Jira rows after loading. | Reads positive worklogs or activity days. Saves logged time or an unknown duration and reason. | JT04 gives 8.00 even with the activity flag off. |
| Explain missing time and possible overload | Employee reads warning labels and daily totals. | Stores source warnings. Calculates daily excess from the employee schedule at display time. | Wednesday's known 9.00 exceeds E01's 8.00 by 1.00. |
| Accept correct work quickly | Employee selects **Confirm** on a known, unreviewed duration. | Validates the saved suggestion, stores final project and hours, marks it confirmed and updates the weekly total in one transaction. | MT01 adds 0.50 once. |
| Correct wrong or incomplete work | Employee selects **Edit**, changes project or hours and selects **Save and confirm**. | Checks project, positive hours, precision, remaining weekly allowance and whether the source version is current. Keeps original details beside final values. | Monday JT01 can change from Portal 3.00 to Internal 2.50. |
| Exclude an incorrect suggestion | Employee selects **Reject**, including on a blank duration. | Marks the suggestion rejected with no final values. It contributes zero and remains visible in history. | Rejecting JT02 leaves the sheet in Draft. |
| Record work with no source | Employee selects **+ Add work**, enters date, project, hours and selects **Save entry**. | Stores a manual row linked to the draft and a unique save identifier. Recalculates the sheet total. | Add 1.25 hours of Portal work on Tuesday. |
| Review decisions and totals | Employee reads **Recorded by day**, reopens the week or selects **View saved sheet**. | Reads confirmed final values, rejected rows, manual entries and the opening amount. Compares the calculation with the stored total. | An old 2.00-hour balance plus 1.25 becomes 3.25. |
| Prevent accidental repeats and partial saves | Employee reloads a week or retries a failed save using the same form. | Source keys, a decision check, a signed version, manual save IDs and transactions prevent repeated contributions or incomplete updates. | Two requests with the same manual save ID create one entry. |
| Maintain existing records | Authorised staff search and filter in Django admin. | The custom timesheet admin disables adding. It exposes existing editable fields such as owner, week, total and status subject to permissions and integrity checks. | A staff status update can change manager visibility. The change supplies no evidence of a manager decision. |

Other implemented interface aids include keyboard navigation, visible focus, small-screen layouts, error feedback, the sign-in visibility toggle and temporary repeat-click protection. They have no timesheet fields of their own.

## 4. Employee functionality

### Pages and controls

| Page or state | Every available action and its effect |
|---|---|
| **Sign in** at `/` | Enter **User ID** and **Password**. **Show** and **Hide** change visibility on this device when JavaScript runs. **Sign in** sends the form. A valid existing session goes straight to the appropriate dashboard. |
| Signed-in navigation | **Skip to content** goes to the main area. **Dashboard** goes through `/` to the correct dashboard. **My Timesheet** opens the current local week. **Sign out** ends the session through a form. |
| **Employee dashboard** at `/employee/` | Read **Total recorded hours**, **Total timesheets**, **Pending review** and **Drafts**. Select **View details** for any listed record. The period label “All displayed weeks” is informational. There is no filter button. |
| **Timesheet details** at `/timesheets/<reference>/` | Read reference, badge, employee name and ID, working period, hours, created date and last updated date. **Return to dashboard** goes back through the role redirect. Use **My Timesheet** to work on a draft. The details page is read-only. |
| **My Timesheet** at `/employee/my-timesheet/` | **Previous Week** and **Next Week** preview adjacent weeks when available. **Choose a date** sets the input. **Load Week** processes that date. **View saved sheet** opens a saved summary when a sheet exists. |
| Preview with no sheet | Read the absence notice. **Load Week** creates a draft if still missing. A week with no sources can have a draft and manual work. |
| Owned draft | Read **Unconfirmed suggestions**, **Suggested hours**, **Hours required** and **Recorded hours**. Inspect seven daily totals, prior work, warnings and remaining suggestions. **+ Add work** opens a form even when no suggestions remain. |
| Unconfirmed suggestion | **Confirm** accepts the saved values when a duration is present. **Edit** opens the editor. **Reject** closes the row with zero contribution. An unknown duration has only **Edit** and **Reject**. Decisions are final in this interface. |
| **Edit suggestion** on the same page | Compare the original project and hours. Choose **Project** and enter **Hours**. **Save and confirm** records both. **Cancel** returns to the week without saving. The date, source and activity name cannot be edited. |
| **Add manual entry** on the same page | Choose **Work date**, **Project** and **Hours**. **Save entry** adds one independent line. **Cancel** discards unsaved input. There is no text description field. |
| **Recorded by day** | Read confirmed, edited, rejected and manual lines. “Edited” appears if final project or time differs. Rejected lines show **Excluded** and 0.00. No change, delete or reopen control is provided for saved lines. |
| Pending review, Approved or Rejected week | Read the status and recorded hours or choose **View saved sheet**. Week navigation and loading other weeks remain available. No draft actions appear. |
| Denied saved reference | **Return to dashboard**, **Dashboard** or **Skip to content** remains available. The detail denial template receives no viewer identity, so the normal role-specific links and sign-out control are absent on that page. A wrong dashboard returns plain text instead. |

### Full employee workflow

1. Sign in with an active employee account. Check the name and code in the header.
2. Review all personal weeks. Use **View details** for the original weekly summary or **My Timesheet** for work entry.
3. Choose a date, check the Monday–Sunday range and select **Load Week** when a create or refresh is intended.
4. Compare each meeting or task with work actually done. Resolve missing time by editing or rejecting. Use **Confirm** only when the proposed hours and project are correct.
5. Add omitted work using a new manual form. Check the revised daily and weekly totals and any warnings.
6. Reopen the week and compare the saved summary with the dashboard. The dashboard adds all owned weeks. It can be higher than the selected week's total.
7. Sign out. The week stays a draft even after every suggestion has been reviewed. There is no Submit action.

**Boundaries.** Employees cannot choose another owner, open a colleague's details, enter the manager dashboard, change a locked week or approve a sheet. They can see their own saved sheets in all four statuses. A rejected **sheet** is locked. A rejected **suggestion** leaves its draft editable.

## 5. Manager functionality

### Pages and controls

| Page | Available actions | Restriction |
|---|---|---|
| **Sign in** at `/` | Enter account details, optionally **Show** or **Hide**, then **Sign in**. | The stored profile determines the role. There is no role selector. |
| Manager navigation | **Skip to content**, **Dashboard**, **Sign out**. | No **My Timesheet** link. A direct visit to that page is denied. |
| **Manager dashboard** at `/manager/` | Read **Pending timesheets**, **Hours awaiting review** and **Employees awaiting review**. Use **View details** on a row. | Both the manager assignment and `pending_review` status must match. The list excludes drafts, approved, rejected and other teams' records. |
| **Timesheet details** at `/timesheets/<reference>/` | Read the employee's identity, working period, total, status and dates. **Return to dashboard** goes to the manager list. | The header identifies the manager. The record identifies the employee. No individual work lines, employee editing, decision buttons or comment box are shown. |
| Access denied | A missing or forbidden detail shows the same denial and return links as for an employee. | A wrong dashboard or employee week URL gives a plain 403 response. Use browser navigation to return. |

### Full manager workflow

1. Sign in as M01. Check the header. The current dashboard shows TS01 and TS02.
2. Compare the two pending sheets with the two employees and 6.00 + 4.00 = **10.00 hours**. If one employee later has two pending weeks, the person still counts once.
3. Select **View details** for TS01. Read E01's 6.00 saved hours and the dates. Return to the dashboard.
4. A link to TS04 gives a denial because it is a draft. TS03 gives the same denial because E03 reports to M02. Changing a manager assignment or status changes visibility on the next request.
5. Sign out. M02's separate dashboard shows TS03 and 7.00 hours. With no eligible sheets, the manager sees zero totals and an empty-list message.

The manager's workflow ends with reading. The system has no manager approval, send-back, rejection reason, notification, team export or leave-action page. Django staff privileges are assigned separately from manager profiles.

## 6. Timesheet business logic

The main evidence is [views.py](../../../portal/views.py), [suggestions.py](../../../portal/suggestions.py), [entries.py](../../../portal/entries.py), [forms.py](../../../portal/forms.py), [models.py](../../../portal/models.py) and the [weekly templates](../../../portal/templates/portal).

### 6.1 Choosing, creating and refreshing a week

1. Django uses UTC as the project time zone. The week and activity checks explicitly use **Asia/Colombo**. Opening My Timesheet with no date selects today's local date.
2. Monday = selected date − its weekday number, where Monday is 0 and Sunday is 6. Sunday = Monday + 6 days. Thursday 10 December 2026 has weekday number 3, so its week is Monday 7 through Sunday 13 December.
3. A GET, including the previous and next links, reads the saved week. It does not generate suggestions. A visible saved week can therefore show an earlier snapshot until **Load Week** runs.
4. A valid POST uses the signed-in employee and Monday to find or create a single sheet. New references start with `TS` followed by 16 uppercase hexadecimal characters from a UUID. A new week starts with 0.00 recorded and opening hours and status Draft. A future week can exist.
5. Only a draft runs `refresh_suggestions`. The refresh checks ownership and status again, updates eligible unreviewed rows, adds new sources and removes obsolete unreviewed rows. Reviewed rows and original source tables stay intact. A successful load redirects to the Monday URL.
6. Draft creation and suggestion refresh have separate transaction boundaries. A failed refresh can leave an existing or newly created draft available for retry. The refresh itself rolls back partial changes. The database permits only one sheet per employee per week, regardless of status.

### 6.2 Calendar meetings

A meeting must belong to the employee, be in the selected week, be **Accepted**, have an end later than its start, and have finished by the current local time. It qualifies exactly at its end time. Cancelled, declined, pending, still-running and future meetings are excluded. Overnight events are not supported by the same-day interval check.

**Duration in hours = (end − start in seconds) ÷ 3,600**, rounded to two decimal places using decimal half-up rounding. The label is **Estimated** because elapsed meeting time is a proposal.

- 09:00–09:30 gives 1,800 ÷ 3,600 = **0.50**. A 20-minute meeting gives **0.33**. A 45-minute meeting gives **0.75**.
- Each meeting is rounded separately before the totals are added. Decimal 1.25 means one hour and 15 minutes.
- Invalid ranges are rejected by model and database validation and excluded by the selection query. The employee screen has no separate list of bad source intervals for correction.

**Overlap rule.** The program compares every pair of eligible meetings on the same date. They overlap when A starts before B ends **and** B starts before A ends. Every meeting involved in a conflict keeps its identity but gets blank hours, **Hours required** and an overlap warning. This also applies to contained, identical or chained intervals.

| Pair | Decision |
|---|---|
| E01 MT02 09:00–10:00 and MT03 09:30–11:00 | Both durations are unknown for automatic counting. The system chooses neither a winner nor a combined duration. The employee can enter actual time or reject either row. |
| E03 MT10 08:00–09:00 and MT11 09:00–10:00 | Touching at 09:00 is allowed. Both count as one suggested hour each. |

The algorithm compares meetings with meetings. A task worklog or manual entry has no start/end interval. The application cannot determine whether it duplicates time spent in a meeting.

### 6.3 Jira activities

The query uses the employee and the dates from Monday through the earlier of Sunday and today. It accepts a positive worklog **or** an activity flag. It uses a daily worklog total. It does not estimate from remaining effort.

| Logged hours | Other activity | Result | Example |
|---|---|---|---|
| Positive | Yes or no | **Logged** with the supplied value | JT01 on Monday gives 3.00. JT04 gives 8.00 despite its false activity flag. |
| Missing or zero | Yes | **Hours required**, blank duration, **No worklog** | JT02 is missing a log. E02's JT09 has a zero log. |
| Missing or zero | No | Excluded | JT05 has no activity and zero time. |
| Any | Any, future date | Excluded until the local date arrives | JT10 appears on Sunday 13 December. |

### 6.4 Suggested, missing, recorded and excess hours

| Value | Exact calculation | What to remember |
|---|---|---|
| Unconfirmed suggestions | Count remaining unreviewed rows, including blanks | Confirming or rejecting removes the row from this count. |
| Hours required | Count unconfirmed rows whose suggested duration is null | This is a number of entries. It does not measure the hours needed to fill a day. |
| Daily suggested hours | Sum only numeric suggested hours on that date among unconfirmed rows | Unknown time contributes no number. The UI keeps the blank visible. |
| Weekly suggested hours | Add the seven daily suggested totals | These hours never automatically enter the recorded total. |
| Daily recorded hours | Confirmed final hours on that date + manual hours on that date | Ignored rows and rejected suggestions contribute zero. Older undated work is excluded here. |
| Weekly recorded hours | Opening hours + all confirmed final hours + all manual hours | Stored in `Timesheet.total_hours`. Old work is counted once. The original proposed value is never added a second time. |
| Suggested excess | Maximum of 0 and (known unconfirmed hours − scheduled hours) for that day | A warning appears only above the schedule. |
| Recorded excess | Maximum of 0 and (dated recorded hours − scheduled hours) for that day | Checked separately from the suggested excess. There is no combined projection warning. |
| Dashboard hours | Sum the stored weekly totals for sheets visible to the viewer | Employees see all owned statuses. Managers see pending direct reports only. |

**Worked capacity examples.** E01 has 1.00 meeting hour plus 8.00 Jira hours on Wednesday. 9.00 − 8.00 gives a 1.00-hour warning. E02 has 5.00 against 4.00 on Friday. E03 has 7.00 against 7.00 on Monday, so no warning. On a scheduled day off, 1.00 against 0.00 gives 1.00 excess. With no schedule row the page says the schedule is unavailable. It never assumes an eight-hour default.

If a day has 5.00 recorded and 4.00 unconfirmed with capacity 8.00, neither figure alone exceeds 8.00. Confirming all 4.00 then makes the recorded total 9.00 and produces a 1.00 warning. The code never fills a shortfall, trims an excess or subtracts leave.

### 6.5 Decisions, input and duplicate prevention

| Action or risk | Implemented rule |
|---|---|
| Confirm | The server uses the saved suggestion's project and hours. Posted replacements are ignored on direct confirmation. The duration must be known and valid. |
| Edit | Opening the form changes nothing. **Save and confirm** stores the final values and marks the row confirmed. Original name, project, hours, label, warning, date, reference and source stay available. There is no intermediate saved edit. |
| Reject | Works even on a blank duration. Stores Rejected, no final hours and an empty final project. The sheet remains Draft. |
| Add manual work | The date must be within the selected week, inclusive. A weekend or future date inside the week is allowed. No meeting or task ID is required. |
| Project choice | The form combines the employee's nonblank Calendar and Jira project names across all dates, removes duplicate names and sorts them. It does not limit choices to eligible suggestions. Without any source project an employee cannot complete the form. |
| Numeric rules | Employee forms require at least 0.01, up to two decimal places and five digits in total. The weekly balance plus the new amount must be at most 168.00. Exactly 168.00 is allowed. An additional 0.01 fails. |
| Daily limit | The current employee form has no separate 24-hour ceiling. A tested 25.00 on an 8.00-hour Monday gives 17.00 excess if the week still fits. Source log and schedule fields have their own 0–24 range. |
| Repeated week or source | Unique keys cover employee + Monday, and sheet + source type + reference + date. Friday JT01 is separate from Monday JT01. Calendar and Jira can also share an ID without merging. |
| Old tab or second decision | A signed version represents the displayed source fields and row identity. A changed saved suggestion must be reviewed again. An already reviewed row cannot be decided again in the portal. The signature compares the stored suggestion, so a feed change becomes visible through refresh. |
| Manual retry | A hidden UUID identifies one save within a sheet. Same ID and same validated values give one entry. Same ID with different valid values fails. Opening a new form issues a new ID, so two intentional entries with identical content may both count. |
| Simultaneous saves | A transaction re-reads the owned draft, verifies its total, changes the row, sums the two sets of entries separately and updates the parent if needed. SQLite lock errors cause up to six attempts in total with brief random waits. Persistent errors produce a retry message. |
| Inconsistent data | If the stored total differs from opening + confirmed + manual, all entry writes stop pending review. The application does not silently replace a staff adjustment. |
| Submission | No action, form or URL moves an employee draft to Pending review. There is no readiness calculation, automatic submission, approval, manager rejection or reopening. Four available sheet statuses alone do not implement those transitions. |

The weekly update sets the sheet's `updated_at` when the amount changes. A rejection that leaves the amount unchanged can update the suggestion without changing the sheet timestamp. “Last updated” is therefore not a complete decision history.

### 6.6 Validation, warnings and feedback

The following catalogue covers the portal's custom validation and warning text, the English Django form errors used here, and relevant record guards. Braces stand for changing values. Browser-native date prompts, generic framework error pages and standard admin wording can vary.

| When it appears | Message or visible response |
|---|---|
| Blank, invalid or ineligible sign-in | “Invalid user ID or password.” The same message covers either field. |
| Wrong dashboard or manager on employee week | “Access denied.” with HTTP 403. A missing or forbidden detail adds “This timesheet is unavailable to your account. Return to your dashboard to see the timesheets you can open.” |
| Missing required field or invalid date | “This field is required.” or “Enter a valid date.” |
| Date too late for a complete week | “Choose a date in a complete Monday to Sunday week.” |
| Manual date outside the week | “Choose a date inside the selected week.” |
| Project unavailable to that employee | “Select a valid choice. {value} is not one of the available choices.” |
| Invalid number or nonpositive hours | “Enter a number.” or “Enter hours greater than zero.” |
| Numeric precision or size | “Ensure that there are no more than 2 decimal places.”, “Ensure that there are no more than 5 digits in total.” or “Ensure that there are no more than 3 digits before the decimal point.” |
| Weekly overflow | “This would exceed the weekly limit of 168 hours.” |
| Entry validation summary | “Check this entry before saving.” Errors appear near visible fields. The form retains attempted input where possible. |
| Invalid or missing hidden manual ID | “Invalid submission. Open Add work again.” The hidden form field validates a required value and can report “Enter a valid UUID.” internally. |
| Manual save repeated | “This manual entry was already saved.” Changed values on that ID give “This form was already saved. Choose Add work for a new entry.” |
| Unknown hours submitted for direct confirmation | “Hours required. Use Edit to enter the missing hours.” |
| Reviewed row or changed version | “This suggestion has already been reviewed.” or “The suggestion changed. Review the updated values before saving.” |
| Inconsistent weekly amount | The page says “The stored total differs from the entries. Please ask for a review before saving.” The save handler says “The stored total differs from the entries. Please ask for a review.” |
| Load retries exhausted | “The database is busy. Please try Load Week again.” |
| Save retries exhausted | HTTP 503, “Could not save. The database is busy. Go back and retry the same form.” |
| Other integrity failure on an accessible save | “Could not save. Reload the week and try again.” Validation errors may supply the more specific model message. |
| Unknown meeting or task duration | “Hours required” with a dash, accessible “Hours unknown” and either “Overlapping meetings” or “No worklog”. The saved meeting warning is “Overlap”. |
| Above schedule | “{amount} suggested hours”, “Daily capacity {amount} h”, “Over capacity by {amount} h” or “Recorded work exceeds the schedule by {amount} h.” |
| Missing schedule | “Schedule unavailable. Daily capacity has not been set.” for suggested rows. “Schedule unavailable.” appears for recorded work when that day has no remaining rows. |
| Guidance and opening amount | “Use Edit to fill missing hours. Confirm and Reject are final.” Older work shows “The weekly total also includes {amount} h of earlier work without daily dates.” |
| Empty dashboard | “You have no timesheets yet.” or “No timesheets are currently awaiting review.” A missing employee name falls back to “Name unavailable”. |
| No saved week | “No timesheet for this week” and “Select Load Week to create a draft and check for meetings and Jira activity.” |
| No remaining suggestions | “No suggestions for this week.” or “No suggestions left to review.” With a zero balance the page adds “This draft has no recorded time.” It offers a new load or another week. |
| Locked week | “{reference} is waiting for manager review.”, “{reference} has been approved.” or “{reference} was rejected.” Followed by “This timesheet is read-only. Suggestions are available only for drafts.” |
| Successful actions | “Suggestion confirmed.”, “Suggestion rejected.” or “Manual entry saved.” The edited confirmation uses the same success message as a direct confirmation. |

**Other error paths.** Signed-out requests to private pages redirect to sign-in. A forbidden write, unknown action, excessive numeric row ID, wrong sheet or mismatched row gives a permission denial. CSRF checks can return 403 before the view runs. A signed-in GET to a POST-only endpoint gives 405. A URL that does not match a route can give 404. These paths do not all render the custom detail denial page.

**Model and import messages.** These apply to data entry, admin, imports or consistency checks. Many cannot occur through ordinary employee buttons.

| Source | Custom validation messages |
|---|---|
| Profiles and meetings | “Account already has the other portal role.” and “Meeting end time must be later than start time.” |
| Draft and date | “Entries require a draft timesheet.” and “Date is outside the timesheet week.” |
| Suggestion source | “New suggestions must start unconfirmed.”, “This suggestion is no longer available.”, “No matching source for this employee and date.” and “Keep the original suggestion and edit the final values.” |
| Suggestion state | “Only confirmed suggestions require final hours and a project.” and the already-reviewed warning above. |
| Manual record | “Enter a project for the manual entry.”, “This manual entry is no longer available.” and “A manual entry must keep its original sheet and save identifier.” |
| Account loader | “Username {code} already exists without its demo profile.”, “{code} is linked to a different account. No changes saved.” or “{reference} conflicts with another sheet for {owner} on {week}. No changes saved.” |
| Activity loader | “Missing employee profiles: {codes}”. The required employees must exist before the import. |

Database checks below also reject invalid values. Their internal errors are distinct from the normal portal messages.

## 7. Database

### 7.1 Physical design and relationships

The database has **eight project tables**. Each has an automatically generated numeric `id` as its primary key. Human-readable IDs such as E01 and TS01 are separate fields. A foreign key stores the related row's numeric ID. For example, `portal_timesheet.employee_id` points to `portal_employeeprofile.id`. The employee's displayed code is `portal_employeeprofile.employee_id`.

```text
Django User ── 0 or 1 ManagerProfile ── many EmployeeProfiles
           └─ 0 or 1 EmployeeProfile      (each has exactly one manager)
A single User cannot hold both profiles.

EmployeeProfile ─┬─ many Timesheets ─┬─ many TimesheetSuggestions
                 │                   └─ many ManualTimesheetEntries
                 ├─ many CalendarMeetings
                 ├─ many JiraTaskActivities
                 └─ one EmployeeWorkingHours row per configured weekday

Suggestion → Calendar or Jira through source type + reference + day
             and the employee who owns the sheet
```

[models.py](../../../portal/models.py) defines two abstract bases. `Profile` supplies the account link and role check. `ValidatedRecord` runs full validation on ordinary saves. Neither has a table. `TimesheetStatus`, `MeetingResponse`, `SourceType`, `SuggestionLabel` and `ConfirmationStatus` are sets of allowed values.

| Model and table | Important fields and purpose | Relationships and rules |
|---|---|---|
| `ManagerProfile` · `portal_managerprofile` | `manager_id` is a unique code up to 32 characters. `user` links to the login. | Unique one-to-one user, Django CASCADE on user deletion. Related employees protect the manager from deletion. |
| `EmployeeProfile` · `portal_employeeprofile` | Unique `employee_id` up to 32 characters, `user` and required `manager`. | Unique one-to-one user with CASCADE. Manager foreign key uses PROTECT. One manager can have many employees. |
| `Timesheet` · `portal_timesheet` | Unique `timesheet_id` up to 32 characters, `employee`, Monday `week_start`, `total_hours`, `opening_hours`, `status`, `created_at` and `updated_at`. | Employee PROTECT. One sheet per employee and Monday. Both hour fields use five digits with two decimal places, 0–168. New sheets preserve the original total as their opening amount. |
| `CalendarMeeting` · `portal_calendarmeeting` | `meeting_id` up to 64, `meeting_date`, `start_time`, `end_time`, `activity_name` up to 200, `project_name` up to 100, `response_status`. | Employee PROTECT. Unique employee + meeting ID + date. End later than start. Responses are accepted, declined, cancelled or pending. |
| `JiraTaskActivity` · `portal_jirataskactivity` | `task_id` up to 64, `activity_date`, `task_title` up to 200, `project_name` up to 100, `has_activity` and nullable `logged_hours`. | Employee PROTECT. Unique employee + task ID + date. Worklog 0–24 with two decimal places or null for unknown. |
| `EmployeeWorkingHours` · `portal_employeeworkinghours` | `weekday` 0–6, `working_hours` 0–24 with two decimal places. | Employee PROTECT. Unique employee + weekday. A missing row differs from a zero-hour schedule. |
| `TimesheetSuggestion` · `portal_timesheetsuggestion` | `timesheet`, `activity_date`, `source_type`, `source_reference_id`, `activity_name`, `project_name`, nullable `suggested_hours`, `suggestion_label`, `warning_message`, `confirmation_status`, nullable `final_hours` and `final_project_name`. | Sheet CASCADE in Django, subject to delete triggers. Unique sheet + source type + source ID + date. A trigger checks the source belongs to the correct employee and day. The source ID is text, without a direct foreign key to either source table. |
| `ManualTimesheetEntry` · `portal_manualtimesheetentry` | `timesheet`, `activity_date`, `project_name` up to 100, `hours` and UUID `save_id`. No separate employee or source. | Sheet PROTECT. Unique sheet + save ID. The date must fall inside the sheet’s week. Project must contain a non-space character. |

**CASCADE** means Django attempts to remove dependent rows with the parent. **PROTECT** prevents deletion while dependent rows exist. Other dependencies and the SQLite triggers can still stop a cascade. No employee delete action exists.

### 7.2 Constraints and status values

| Area | Named constraints and effect |
|---|---|
| Sheet | `unique_employee_week`, `week_starts_monday`, `valid_week_hours`, `valid_opening_hours` and `valid_status`. Status values are `draft`, `pending_review`, `approved` and `rejected`. |
| Sources | `unique_meeting_day`, `meeting_ends_later`, `valid_meeting_response`, `unique_task_day` and `valid_logged_hours`. |
| Schedule | `unique_employee_weekday`, `valid_weekday` and `valid_working_hours`. The positive integer field supplies the lower bound of zero. |
| Suggestions | `unique_sheet_source_day`, `valid_source_type` (calendar/jira), `valid_suggestion_label` (logged/estimated/hours_required), `valid_suggested_hours` (0–24 or null), `valid_suggestion_decision` and `valid_final_hours`. |
| Manual work | `unique_manual_save`, `valid_manual_hours` and `manual_project_required`. |

Confirmed rows need a final number and a nonblank final project. Unconfirmed and rejected rows require null final hours and an empty final project. The storage checks for manual and final amounts permit nonnegative numbers below 1,000 with up to two decimal places. Employee forms and the weekly service apply stricter positive and 168-hour checks. Direct database values do not, by themselves, guarantee that the weekly sum is correct.

### 7.3 Migration history and live triggers

All five [portal migrations](../../../portal/migrations) are marked applied. Dates below match the local migration records. A trigger is a database rule that runs automatically when a row changes, including some writes that skip Python validation.

| Migration | Date | Change |
|---|---|---|
| [0001_initial](../../../portal/migrations/0001_initial.py) | 12 Dec 2026 | Created both profiles, manager assignments and weekly sheets. Depends on the configured Django user model. |
| [0002_sqlite_integrity](../../../portal/migrations/0002_sqlite_integrity.py) | 12 Dec | Checked existing role conflicts and hour precision. Added six insert/update guards. |
| [0003_pb02_data](../../../portal/migrations/0003_pb02_data.py) | 12 Dec | Created Calendar, Jira, schedule and suggestion tables. Initially restricted suggestions to Unconfirmed. This migration creates structure. The management command supplies the sample records. |
| [0004_pb02_integrity](../../../portal/migrations/0004_pb02_integrity.py) | 12 Dec | Checked existing links and added seven guards for valid sources, draft weeks and protected relationships. |
| [0005_pb03_storage](../../../portal/migrations/0005_pb03_storage.py) | 15 Dec | Created manual work, final fields and opening hours. Replaced the unconfirmed-only constraint, copied existing totals to opening hours without resetting old update times, restored earlier guards after SQLite table changes and added nine guards. |

Migration 0005 protects against an unsafe reversal. It refuses to revert to PB-02 if manual work exists, any suggestion has been reviewed or totals differ from opening amounts. The current data meets these stop conditions. No reversal was attempted.

**All 22 triggers observed in SQLite** are grouped below. Each paired suffix represents two separate triggers.

| Trigger name or pair | Count | What stops the write |
|---|---:|---|
| `portal_employeeprofile_user_id_insert/update` and `portal_managerprofile_user_id_insert/update` | 4 | The account already has the opposite portal role. |
| `portal_timesheet_total_hours_insert/update` | 2 | Stored total has more than two decimal places. |
| `pb02_suggestion_insert/update` | 2 | No matching source for this owner and day, date outside the week or sheet not in Draft. |
| `pb02_calendar_delete/update` and `pb02_jira_delete/update` | 4 | A referenced source would be removed or its employee, reference or day changed. Other source details can change. |
| `pb02_sheet_update` | 1 | Changing the owner or week of a sheet with suggestions. |
| `pb03_opening_insert/update` | 2 | New opening amount differs from the initial total, or an existing opening amount would be overwritten. |
| `pb03_sheet_update` | 1 | Changing the owner or week of a sheet with manual work. |
| `pb03_suggestion_insert` | 1 | A new suggestion starts in any reviewed state. |
| `pb03_suggestion_update` | 1 | Changing identity, resetting a reviewed row to unconfirmed or changing source details while recording or keeping a decision. |
| `pb03_suggestion_delete` | 1 | Deleting a reviewed suggestion or one on a locked sheet. |
| `pb03_manual_insert/update` | 2 | Missing matching draft, date outside the week, or changing the existing sheet link or save ID during update. |
| `pb03_manual_delete` | 1 | Removing manual work on a locked sheet. |

<details>
<summary>Exact SQLite guard messages for the developer and QA team</summary>

The database can raise the messages below on invalid writes. They are useful when interpreting a failed import or test. Portal users normally receive the form or retry messages in section 6.

| Group | Guard messages |
|---|---|
| 0002 | “Manager account cannot be an employee”, “Employee account cannot be a manager”, “Hours must have at most two decimal places” |
| 0004 | “Suggestion requires a matching source and draft week”, “Source is referenced by a timesheet suggestion”, “Cannot change the owner or week of a sheet with suggestions” |
| 0005 balances | “A new sheet must preserve its initial recorded hours”, “Opening hours cannot be overwritten”, “Cannot change the owner or week of a sheet with manual work” |
| 0005 suggestions | “New suggestions must start unconfirmed”, “Keep the original suggestion and edit the final values”, “Only unreviewed draft suggestions can be removed” |
| 0005 manual entries | “Manual work requires a matching draft week”, “Manual work must keep its draft week and save identifier”, “Manual work on a locked sheet cannot be removed” |

The historical migration safety checks can also raise “Resolve accounts with both portal roles before migrating.”, “Review hours with more than two decimals before migrating.”, “Review the source and week of suggestion {id}.” and “PB-02 cannot preserve the recorded PB-03 data. Keep the current database.”

</details>

The service enforces final employee decisions. The trigger rules alone do not prevent every possible change between reviewed states, a staff change to a stored total, or every edit to manual work on a draft. Database protection and portal permissions have different jobs.

### 7.4 Django's own data

| Model or supporting table | Information and relationship |
|---|---|
| `User` / `auth_user` | Unique username, name, account credential hash, active/staff/superuser flags and account dates. Portal profiles link here. No hashes are reproduced. |
| `Group` / `auth_group` and `Permission` / `auth_permission` | Named groups and allowed operations, connected to content types. `auth_user_groups`, `auth_user_user_permissions` and `auth_group_permissions` join users, groups and permissions. Portal roles use profiles. |
| `ContentType` / `django_content_type` | Identifies an app and model for permissions and admin records. |
| `Session` / `django_session` | Session identifier, encoded session data and expiry. Session contents were excluded from this analysis. |
| `LogEntry` / `django_admin_log` | Staff actions with the acting user, object reference, action, change information and time. It does not provide a full employee decision history. |
| `django_migrations` | Applied application name, migration name and date. `sqlite_sequence` is SQLite's internal numbering table. |

**Saving and reading.** Ordinary model saves call `full_clean()` through the base classes or the sheet override. Reads start from `visible_timesheets` and often use `select_related` to fetch employee information together. A weekly read groups related suggestion and manual rows by day. Entry writes compute separate sums so two manual lines cannot multiply the same confirmed value through a database join. The application reads the saved total directly for dashboards and detail pages.

## 8. Frontend and backend

### 8.1 Complete URL and page map

[config/urls.py](../../../config/urls.py) maps `/admin/` to Django's built-in admin and passes the remaining paths to [portal/urls.py](../../../portal/urls.py). The eight portal route names use the `portal:` namespace.

| Path | Method and route name | View and result |
|---|---|---|
| `/` | GET, POST · `sign_in` | `sign_in` renders `sign_in.html`, or redirects a valid user to the correct dashboard. |
| `/employee/` | GET, HEAD · `employee` | `dashboard(role="employee")` renders `dashboard.html` for the owner. |
| `/manager/` | GET, HEAD · `manager` | `dashboard(role="manager")` uses the same template for the pending team list. |
| `/employee/my-timesheet/` | GET, POST · `my_timesheet` | `my_timesheet` and `week_page` render `my_timesheet.html`. POST loads the selected week and normally redirects. |
| `/employee/my-timesheet/<reference>/suggestions/<row_id>/` | POST · `decision` | `record_work` handles `confirm`, `edit_confirm` or `reject`. The integer row ID is the database key. MT01 is a separate source code. |
| `/employee/my-timesheet/<reference>/manual/` | POST · `manual_entry` | `record_work` without a row ID handles a manual save. |
| `/timesheets/<timesheet_id>/` | GET, HEAD · `timesheet_detail` | `timesheet_detail` renders `timesheet_detail.html` or `access_denied.html` with 403. |
| `/sign-out/` | POST · `sign_out` | `sign_out` ends the session and redirects to `/`. No separate logout page. |
| `/admin/` and built-in subpages | Framework routes | Staff login, index, account/group management and permitted model list, add, view, change, history and delete screens. Capabilities depend on model permissions and the custom admin rules. |

`?date=2026-12-07` previews a week. Adding `&edit=<row_id>` opens a matching unconfirmed row. Adding `&add=1` opens the manual form. `#entry-editor` and `#recorded` are page locations. These are states of the same page. The two save URLs render the weekly page again on form validation errors, preserving inputs and week links.

### 8.2 Forms, templates and static files

| Form in [forms.py](../../../portal/forms.py) | Fields and responsibility |
|---|---|
| `SignInForm` | Adapts Django's AuthenticationForm. Uses the username as User ID, preserves password input spacing and verifies exactly one role. Both fields share a visible error. |
| `WeekSelectionForm` | A date input in year-month-day format. Checks that a Sunday can be represented. The server calculates the week. |
| `EntryForm` | Employee-specific project choice and decimal hours. Used for both direct and edited confirmations. |
| `ManualEntryForm` | Extends EntryForm with a date limited in the browser and on the server plus a hidden UUID for retries. |

All 15 project templates are in [portal/templates/portal](../../../portal/templates/portal).

| Templates | Role |
|---|---|
| `base.html`, `brand.html`, `icon.html` | HTML shell, title, viewport, shared styles and deferred script, product mark and inline icons. |
| `workspace.html`, `back.html` | Signed-in navigation, skip link, identity and sign-out form, plus a return link through the role-aware home route. |
| `sign_in.html` | Account fields, shared error, visibility toggle and sign-in button. |
| `dashboard.html`, `metric.html`, `status.html` | Both dashboards, reusable number cards and readable status badges. |
| `timesheet_detail.html`, `access_denied.html` | Saved record view and a general denial without private record details. |
| `my_timesheet.html` | Date picker, week links, summary, feedback and branches for absent, draft, empty or locked weeks. |
| `suggestions.html` | Day headings, warnings, source IDs, names, projects, duration, label, review status and available actions. |
| `recorded_work.html` | Daily amounts, opening balance, mismatches, recorded capacity warnings, original and final values and Add work. |
| `entry_form.html` | Shared editor for corrections and manual entries, bound errors, hidden metadata, save and cancel. |

[portal.css](../../../portal/static/portal/portal.css) styles sign-in, dashboards, summary cards, badges, tables, week picker, warnings, history and forms. Media rules at widths including 1,100, 999, 920, 680 and 360 pixels change the layout. Suggestions become grouped cards at narrower widths. Labels, focus outlines, text status and alerts support keyboard and assistive use.

[portal.js](../../../portal/static/portal/portal.js) shows the visibility control, switches **Show/Hide**, changes **Load Week** to “Loading…” and announces “Loading week…”. It prevents accidental double submission. The week button resets on input or page display and after five seconds. Work forms use `aria-busy` for up to five seconds while preserving the clicked action. These timers do not resend a request. On leaving a workspace page, the script hides private content. A restored history page reloads to check the session. Core links and forms use normal HTTP and can work without JavaScript.

### 8.3 Follow one action through the system

An employee edits Monday JT01 to 2.50 hours. The Edit link reads the draft. The form sends the chosen project, amount, action, source version and request protection field. Django checks the session and POST method. `record_work` calls `save_entry`. The service rechecks the owned draft and its current total, finds the unreviewed row and checks that it has not changed. The form validates the choices. The service stores the final values and recalculates the total together. The browser is redirected to the same Monday. The next GET shows the revised history, amount and message. If validation fails, the user can correct the form without creating a partial entry.

## 9. Security

This is a review of the application's existing controls and test evidence. It does not certify a deployed service. No real account password was tested or reproduced.

### Controls in the current code

| Area | Implemented protection | Evidence |
|---|---|---|
| Authentication | Django's standard user backend validates sign-in. The form requires an active account with exactly one profile. Blank fields, unknown IDs and invalid sign-ins share one error. There is no public registration. | [forms.py](../../../portal/forms.py), [test_auth.py](../../../portal/test_auth.py) |
| Authorisation | Each dashboard rechecks its role. `visible_timesheets` gives no rows to unauthenticated, inactive or invalid profiles. Details start from the same filtered query. Managers need both a direct assignment and a pending sheet. | [permissions.py](../../../portal/permissions.py), [test_access.py](../../../portal/test_access.py) |
| Employee changes | The server chooses the owner from the session. On every write it rechecks the employee, saved Draft status, sheet reference and row membership. A stale signed version or completed decision cannot silently replace work. | [entries.py](../../../portal/entries.py), [test_pb03_decisions.py](../../../portal/test_pb03_decisions.py) |
| Sessions | Django stores sessions in the database. Login establishes a session. POST sign-out clears it. Effective cookie lifetime is 1,209,600 seconds (14 days), with HttpOnly and SameSite Lax. Closing the browser is not configured to end the session. Saving on every request is off. | Effective Django settings and [views.py](../../../portal/views.py) |
| Form requests | Django's cross-site request forgery protection (CSRF) requires a valid request token on unsafe browser submissions. Sign-out and entry actions require POST. Code and tests include CSRF checks for login, logout, week loads and entries. | [settings.py](../../../config/settings.py), templates and tests |
| Privacy in the browser | Private views use `never_cache`. The history script hides workspace content and reloads restored pages. Unknown and forbidden detail references share the same 403 result. | [portal.js](../../../portal/static/portal/portal.js), access and dashboard tests |
| Input and output | Typed fields check dates, choices, decimal precision and identifiers. Django template escaping, ORM queries, model checks, constraints and triggers provide further protection. Security and clickjacking middleware are enabled. | Forms, models, migrations and middleware configuration |
| Administration | Staff status and Django permissions govern admin access independently of the two portal roles. A staff account can administer records without having a portal profile. | [admin.py](../../../portal/admin.py), acceptance tests |

### Limitations to address before wider use

1. **Development configuration.** Debug mode is on. The host allow-list is empty, and a signing secret is present as a literal in tracked settings. Keep its value private. Before deployment use a fresh externally managed value, disable debugging and configure actual allowed hosts.
2. **Transport and sessions.** The effective settings do not force HTTPS or mark the session and CSRF cookies as secure-only. Configure these for the intended hosting setup and agree on suitable session expiry for shared machines. Sign out explicitly.
3. **Account controls.** No project-specific rate limiting, multi-factor step, self-service account recovery or lockout workflow was found. The standard password validators are configured. Review staff permissions and account provisioning before bringing real employee data into the system.
4. **Data handling.** SQLite, backups and session storage depend on local file access controls. The database is ignored by Git. The review could not establish device encryption, backup retention, hosting controls or deployment settings.
5. **Project authorisation.** Demo project choices come from personal source records. There is no approved project-assignment register. A new employee with no activity feeds has no selectable project.
6. **Audit and consistency.** Original and final values are preserved, but there is no full history of decisions, reasons or actor timestamps. Staff edits can produce a balance discrepancy that stops employee saves. Establish a documented correction process.
7. **End-user verification.** Test cases support the access checks. A new live browser history, accessibility or deployment security assessment was outside this read-only review. Avoid treating developer evidence as a guarantee for every browser.

## 10. Git and GitHub history

### Repository and commands

The repository has a full local Git history with a single remote, [smart-leave-time/New-Smart-Time](https://github.com/smart-leave-time/New-Smart-Time), for fetch and push. The remote default is `main`. There are 22 commits reachable from the fetched main, including four merges, and 176 files in that committed tree. The following commands ran from the project root.

```text
git status
git remote -v
git fetch origin
git branch -avv
git --no-pager log --all --graph --oneline --decorate
git --no-pager log --all --date=short --pretty=format:"%h %ad %s"
git --no-pager log origin/main --merges --oneline
git stash list
```

The requested fetch succeeded and updated the local remote-tracking reference `origin/main` from `7cb4a2d` to `789deac`. Fetch updates Git metadata. It did not move local `main`, change the checked-out branch, merge files or publish work. Additional read-only checks included remote heads and pull request refs, merged branches, commit parents, tree comparison, full untracked status and the stash inventory.

### Branches after fetch

| Branch | Local | Origin | Relationship and purpose |
|---|---|---|---|
| `main` | `7cb4a2d` | `789deac` | Local is 0 ahead and 3 behind. It ends at PB-02. The three additional remote commits are `30a95b3`, `f3c6e0d` and `789deac`. |
| `feature/pb01-centralized-system` | `5d120ca` | `5d120ca` | In sync and merged. Accounts, roles, saved access and dashboards. |
| `feature/pb02-timesheet-suggestions` | `2253beb` | `2253beb` | In sync and merged. Weekly drafts and sample-based suggestions. |
| `feature/pb03-timesheet-confirmation` | `f3c6e0d` | `f3c6e0d` | **Checked out**, in sync and merged. Decisions, manual work and recalculated totals. |

All three feature tips are ancestors of `origin/main`. `HEAD` and `origin/main` have the same file tree, `9728e1e50231db5df08b1ffee49fe02a4abad393`, despite the different commit IDs. The current application code matches that committed tree. The exact tested commit is `f3c6e0dca2339f6d494db575bbd58af4eb292473` and the fetched main commit is `789deacdd7fac34883004c013c10a7cbce9346b5`. Local documentation edits are separate. No additional branch or tag was advertised by the remote check.

### Complete chronological main history

Times are local to Colombo in 2026. The descriptions combine commit subjects with the changed files. Merge rows link to the pull request numbers recorded in Git.

| Date and time | Commit | Change |
|---|---|---|
| 12 Dec 12:05 | `ffc289a` | Initial Django skeleton, configuration, portal files, requirements and ignore rules. |
| 12 Dec 13:13 | `2ac7924` | PB-01 requirements, profiles, employee assignments, sheet storage, admin, migrations 0001–0002, loader and tests. |
| 12 Dec 13:54 | `08493a3` | Sign-in, role routing, sessions, forms, initial templates, styling, script and authentication tests. |
| 12 Dec 13:58 | `97d33cc` | [PR #1](https://github.com/smart-leave-time/New-Smart-Time/pull/1) merged early PB-01 through `08493a3`. |
| 12 Dec 14:02 | `d8205c9` | Stage 03 authentication guide. |
| 12 Dec 14:18 | `3a7d65f` | Shared filtered queries, record restrictions, detail and denial pages and access tests. |
| 12 Dec 14:45 | `5e5b5b6` | Responsive employee and manager views, summary cards, shared layout and dashboard tests. |
| 12 Dec 14:46 | `618fae7` | Additional stage 03 and 04 technical guides. |
| 12 Dec 15:21 | `2dfc1e8` | Acceptance and regression tests, including the workbook access combinations. |
| 12 Dec 15:23 | `7a9aa76` | Sign-in markup, styling, error handling, requirements, README and PDF handling. |
| 12 Dec 15:41 | `5d120ca` | PB-01 technical handover, evidence, access diagram and README updates. |
| 12 Dec 21:05 | `1faff71` | [PR #2](https://github.com/smart-leave-time/New-Smart-Time/pull/2) merged the remaining PB-01 branch through `5d120ca`. |
| 12 Dec 21:48 | `4a93141` | PB-02 requirements, sample workbook, business rules, wireframe and UML. |
| 12 Dec 22:51 | `97fb0d1` | Source, schedule and suggestion data model, migrations 0003–0004, JSON, loader and related tests. |
| 12 Dec 23:39 | `ebf5910` | Employee week selection, draft reuse/creation, page, routes and week tests. |
| 14 Dec 18:37 | `d5d5a49` | Generated suggestions, overlap handling, schedule checks and calculation tests. |
| 15 Dec 08:33 | `16cb51e` | Responsive suggestion display, navigation, loading feedback, UI tests, report and screenshots. |
| 15 Dec 09:02 | `2253beb` | Added the Stage 06 report and eight PB-02 regression tests. The separate Stage 07 handover is absent from this commit despite the broad subject. |
| 15 Dec 15:51 | `7cb4a2d` | [PR #3](https://github.com/smart-leave-time/New-Smart-Time/pull/3) merged PB-02 through `2253beb`. |
| 15 Dec 16:21 | `30a95b3` | PB-03 Stage 01 requirements, BA, developer, QA and Scrum preparation, analysis and plan. |
| 15 Dec 20:48 | `f3c6e0d` | Storage migration 0005, entry service, forms, routes, templates, weekly totals, tests, UI and handovers. |
| 15 Dec 20:50 | `789deac` | [PR #4](https://github.com/smart-leave-time/New-Smart-Time/pull/4) merged PB-03 through `f3c6e0d`. Current fetched main. |

The remote pull request head references for #1–#4 match the four merged feature commits. Git establishes the merges. It does not identify an independent QA decision or prove that a particular review, automated check or deployment took place.

### Local changes and stash

**Before this report** there were no staged changes. Full status showed **5 modified tracked files, 72 tracked paths absent and 82 untracked files**. All were under `docs/`. The short status grouped untracked folders. The tree in section 1 lists each current file individually. This report adds one untracked file at the repository root.

- The five modified files are `docs/PB01/01-Requirements/Requirements.md`, `docs/PB01/05-Study-Materials/Review-and-demo.md`, `docs/PB02/01-Requirements/Requirements.md`, `docs/PB03/README.md` and `docs/PB03/01-Requirements/Requirements.md`.
- I matched the 72 absent paths by backlog item and filename against the untracked files. **71** have a same-name file elsewhere within the same item. Of those, **54** have matching content after line ending normalisation and **17** differ. These are likely moves or reorganised copies. Git has not staged them as renames.
- The remaining old path, `docs/PB01/Stage-022Guide.pdf`, shares the exact committed Git file object with `Stage-02-Guide.pdf`. The retained guide is in `Study-Materials/`. There is no evidence of a lost distinct guide from that duplicate.
- The other 11 untracked files are `docs/README.md`, the combined study ZIP and, for each item, its study ZIP, study README and `00-Start-Here.pdf`. No application source, migration or test changes appeared in the initial status.

| Old locations | Current local locations | Matched content / changed content |
|---|---|---:|
| PB-01 root planning and stage PDFs, review prompt and draft README | `Planning/`, `Study-Materials/` and `Archive/` | 12 / 0, plus the duplicate above |
| PB-02 root rules, wireframe, diagrams, guides, screenshots and report | `Planning/`, `Study-Materials/`, `Study-Materials/Markdown/` and `Reports/` | 19 / 5 |
| PB-03 original BA, Scrum, QA, developer, plan, stage guides, evidence, ZIPs and reports | `Planning/`, `Archive/`, `Study-Materials/` and `Reports/` with subfolders | 23 / 12 |

**One stash** exists, `stash@{0}` at `9382f33`, dated 15 December at 15:51:53, titled “On main: Backup PB02 and PB03 documents before updating branches”. Its index snapshot `b0b8812` and untracked snapshot `21e4573` appear in the all-refs graph. Those are stash support commits based on `1faff71`. They are separate from product milestones.

The stash inventory has **52 files**. PB-02 contributes 24 developer files, 16 QA files and two Stage 07 guide files. PB-03 contributes ten preparation files across BA, developer, QA, Scrum and README. Some PB-03 subject matter now exists in the checkout. Compare versions before any later recovery. No stash contents were applied, restored or dropped.

### What remains unverified on GitHub

A separate unauthenticated GitHub metadata request returned HTTP 404. Git access did succeed. An unauthenticated 404 does not establish repository visibility or the absence of issues. The Git evidence confirms all four merges and the current heads. Open issues, review comments, individual approvals, branch protections, hosted check results, release records and deployment status could not be established. No tracked GitHub Actions workflow was found. No specific open pull request is established by this review.

The team should record PR #4 and its main commit in its tracker, decide how to publish the local documentation work and compare the PB-02 stash pack. A later local main update is needed for anyone intending to demonstrate from that local branch. This analysis did not perform it.

## 11. Testing and verification

### 11.1 Commands executed for this report

The existing Windows virtual environment ran Python 3.14.6, Django 6.0.11 and SQLite 3.50.4. Python bytecode writing was disabled. Tests used Django's separate in-memory SQLite test database. The application database was neither seeded nor migrated. The SHA-256 fingerprint of `db.sqlite3` was identical before and after testing (`AF95DFF7…17161`).

| Command | Observed outcome | Exit |
|---|---|---:|
| `python manage.py check` | System check identified no issues, 0 silenced. | 0 |
| `python manage.py makemigrations --check --dry-run` | No changes detected. No migration file created. | 0 |
| `python manage.py migrate --check` | Completed silently. No unapplied migrations reported. | 0 |
| `python manage.py showmigrations` | All 23 entries marked applied. Admin 3, auth 12, contenttypes 2, portal 5, sessions 1. | 0 |
| `python manage.py test` | Found and ran **178 tests in 23.797 seconds**. Final result **OK**. | 0 |

| Discovered | Ran | Passed | Failures | Errors | Skipped |
|---:|---:|---:|---:|---:|---:|
| 178 | 178 | 178 | 0 | 0 | 0 |

The count is for one full run. A separate test discovery by module confirmed the breakdown. The run checks the current application code on the PB-03 branch, whose committed tree matches fetched main. It is not a new installation or a hosted GitHub run. Passing tests do not measure percentage code coverage.

### 11.2 Categories and regression coverage

All modules below are under `portal/`. Together they cover **57 PB-01 + 67 PB-02 + 54 PB-03 = 178**.

| Item | Module | Passed | What the tests protect |
|---|---|---:|---|
| PB-01 | [tests.py](../../../portal/tests.py) | 18 | Imports, account conflicts, assignments, admin and database checks |
| PB-01 | [test_auth.py](../../../portal/test_auth.py) | 11 | Sign-in, inactive and conflicting profiles, sessions, redirects, cache and CSRF |
| PB-01 | [test_access.py](../../../portal/test_access.py) | 15 | Ownership, direct links, reassignment, status, missing and forbidden sheets |
| PB-01 | [test_dashboard.py](../../../portal/test_dashboard.py) | 9 | Counts, totals, badges, names, empty lists and navigation |
| PB-01 | [test_acceptance.py](../../../portal/test_acceptance.py) | 4 | Admin creation, saved links, shared error and 20 workbook access combinations inside one test |
| PB-02 | [test_pb02_data.py](../../../portal/test_pb02_data.py) | 19 | Source validation, schedules, repeated imports and links |
| PB-02 | [test_pb02_week.py](../../../portal/test_pb02_week.py) | 14 | Week boundaries, permissions, preview, draft reuse and simultaneous requests |
| PB-02 | [test_pb02_suggestions.py](../../../portal/test_pb02_suggestions.py) | 16 | Meeting eligibility, rounding, overlaps, time zones, warnings, rollback and refresh |
| PB-02 | [test_pb02_ui.py](../../../portal/test_pb02_ui.py) | 10 | Grouped display, missing values, navigation, warnings and locked pages |
| PB-02 | [test_pb02_regression.py](../../../portal/test_pb02_regression.py) | 8 | Workbook matching, repeat load, privacy, clock changes, empty weeks and temporary database locks |
| PB-03 | [test_pb03_data.py](../../../portal/test_pb03_data.py) | 17 | Storage, source preservation, locked sheets, upgrade path and triggers |
| PB-03 | [test_pb03_decisions.py](../../../portal/test_pb03_decisions.py) | 12 | Confirm, explicit edits, rejection, stale tabs, permission and rollback |
| PB-03 | [test_pb03_manual.py](../../../portal/test_pb03_manual.py) | 11 | Date, project, precision, weekly limits, duplicate requests, previous balances and totals |
| PB-03 | [test_pb03_ui.py](../../../portal/test_pb03_ui.py) | 8 | Form state, CSRF, warnings, final decisions and retry advice |
| PB-03 | [test_pb03_workflow.py](../../../portal/test_pb03_workflow.py) | 6 | Multiple accounts, different weeks, changed access and concurrent manual saves |

**Regression** means checking that older features still work after new changes. The current full run retains the 57 original tests and 67 PB-02 tests. The earlier progression of 57 → 124 → 141 → 178 describes cumulative suites. Adding those totals together would double-count many tests.

### 11.3 Additional read-only checks in this review

- SQLite integrity returned `ok`. The foreign-key check returned no violations. All 11 stored totals matched the opening amount plus confirmed and manual work.
- Compared all 12 meetings, 11 Jira rows and 21 schedule rows with the JSON source. They matched after normalising the meeting response case. The two example dates were evaluated through `source_rows` with explicit local times in memory. No suggestion was saved by this check.
- Called the Django views with **50 read-only GET requests** using RequestFactory and the five sample profiles, with the database opened read-only. These covered home, both dashboards, the selected week and six detail references per profile. Results were 5 role redirects, 17 permitted pages and 28 denials. This exercises the views directly. It bypasses real sign-in, session middleware and a browser.
- Checked representative form errors for missing, out-of-week or invalid dates, invalid choices, nonpositive values, decimal precision and invalid save IDs without saving. Checked manual workbook IDs and statuses separately.
- These observations are outside the 178 automated tests. No fresh browser session, password check, live service, manual approval or deployment exercise was performed.

### 11.4 Earlier developer evidence and independent QA

| Item | Earlier developer evidence | Independent evidence inspected |
|---|---|---|
| PB-01 | The Stage 06A guide describes 55 Chrome layout checks and Chrome/Edge Back behaviour. The [Stage 07 developer report](../../PB01/04-Testing/Developer-Test-Report.md) records two successful 57-test runs and says no new manual browser run was done at Stage 07. | All **28** rows of [QA-Checks.csv](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB01/04-Testing/QA-Checks.csv) say **Not run**. |
| PB-02 | The UI report includes 12 screenshots and discusses keyboard, no-JavaScript and interrupted-load behaviour. The [Stage 06 report](../../PB02/04-Testing/Reports/Stage-06-Developer-Test-Report.md) reports 124 passing Django tests, two passing additional Chrome checks and one failed forced reference collision. | All **14** QA rows in [PB02-Sample-Data.xlsx](../../PB02/01-Requirements/PB02-Sample-Data.xlsx) say **Not run**. The separate sign-off template in the stash plans eight additional cases, 22 total. No completed decision was found. |
| PB-03 | The [Stage 06 report](../../PB03/04-Testing/Reports/Stage-06-Developer-Test-Report.md) records 178 passes, headless Chrome at 375, 768, 1024, 1366 and 1440 px, keyboard cancellation, editing, rejection, manual validation, persistence and manager denial. [Three images](../../PB03/04-Testing/Reports/Evidence) show the starting week, saved result and mobile validation. | The [developer manual workbook](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB03/04-Testing/Reports/Stage-06-Manual-Testing.xlsx) and [QA scenarios](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB03/04-Testing/QA-Handover/Test-Scenarios.xlsx) use the same P01–P56 IDs. All **56** are Pending in each. The [regression workbook](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB03/04-Testing/QA-Handover/Regression-Testing.xlsx) reuses 29 of those IDs, all Pending. The [sign-off template](../../PB03/04-Testing/QA-Handover/QA-Sign-Off-Template.md) is pending. |

Earlier browser scripts are described as external to the repository. The screenshots and developer notes are evidence of that earlier work. They do not establish independent approval of the merged commit. The current database also differs from the historical test snapshots.

### 11.5 Defects, fixes and outstanding checks

| Finding | Evidence and current assessment | Next verification |
|---|---|---|
| Generated sheet reference collision | PB-02 Stage 06 reported a deliberate same-ID test for two different weeks. The second load returned HTTP 500. Existing data survived. `load_employee_week` still recovers by finding the requested week. When that week is absent it re-raises the validation error. No new collision was induced in this review. | Add a focused isolated regression test, generate another reference on a genuine collision and test a controlled failure if retries run out. |
| Simultaneous manual saves | PB-03 previously reported losing one of two distinct saves during SQLite contention. The current handler retries the full transaction. Both concurrency tests passed in this review. | Check longer contention with several users. After six unsuccessful attempts the save path still returns 503. |
| Missing favicon | PB-03 browser evidence reports a 404. No favicon asset appears in the project tree. | Low-priority presentation cleanup. No new browser request verified it here. |
| Reconciliation | A staff edit can leave the parent total inconsistent. The portal detects this and stops writes. | Agree how an authorised reviewer corrects the record while preserving the reason and previous figures. |
| Manual and business review | No completed independent QA approval, dated BA decision or published-build browser retest was verified. | Test the exact main revision in an isolated environment. Record failures and retests. Include two browser profiles, restart and Back behaviour, keyboard, screen reader, zoom, physical phones, other browser engines and realistic concurrency. |

## 12. Sample data and demonstration

### 12.1 Accounts and starting totals

The five portal IDs below are present, active and linked to their respective profiles. Their assignments match the sample loader. No sign-in credentials are included. Use the team's privately provisioned access. The local database also contains one separate staff/superuser account whose identity is omitted.

| ID | Role and assignment | Original four-sheet sample | Current local dashboard |
|---|---|---|---|
| E01 | Employee, reports to M01 | TS01 + TS04 = 8.00 | **18.25** across 6 sheets, 5 drafts and 1 pending |
| E02 | Employee, reports to M01 | TS02 = 4.00 | **9.00** across 4 sheets, 3 drafts and 1 pending |
| E03 | Employee, reports to M02 | TS03 = 7.00 | **7.00** across 1 pending sheet |
| M01 | Manager of E01 and E02 | TS01 + TS02 = 10.00 | **10.00** across 2 pending sheets for 2 employees |
| M02 | Manager of E03 | TS03 = 7.00 | **7.00** across 1 pending sheet for 1 employee |

Managers see a subset of the same sheets. Do not add manager totals to employee totals. The current database contains **11 sheets, 8 drafts, 3 pending, 0 approved and 0 rejected sheets**. The sum across the 11 sheets is **34.25**. The 14 suggestions include 11 unconfirmed, two confirmed and one rejected. There are three manual entries.

### 12.2 Every local timesheet

The dates below start on Monday. Each sheet covers seven days. The long references were generated locally and will differ in a new installation.

| Reference | Owner | Week starting | Status | Opening | Recorded |
|---|---|---|---|---:|---:|
| TS04 | E01 | 23 Nov 2026 | Draft | 2.00 | 2.00 |
| TS01 | E01 | 30 Nov 2026 | Pending review | 6.00 | 6.00 |
| TS02 | E02 | 30 Nov 2026 | Pending review | 4.00 | 4.00 |
| TS03 | E03 | 30 Nov 2026 | Pending review | 7.00 | 7.00 |
| TS613B42BD523C4E7C | E01 | 7 Dec 2026 | Draft | 0.00 | 10.25 |
| TS6A3FC6F59BFA4F43 | E02 | 7 Dec 2026 | Draft | 0.00 | 5.00 |
| TSE8B998646DBB4915 | E01 | 14 Dec 2026 | Draft | 0.00 | 0.00 |
| TS2E1B25A6E01F43EC | E02 | 14 Dec 2026 | Draft | 0.00 | 0.00 |
| TSDD514E5F78F24259 | E01 | 21 Dec 2026 | Draft | 0.00 | 0.00 |
| TSBE10AA0F065447E0 | E02 | 21 Dec 2026 | Draft | 0.00 | 0.00 |
| TS14B1E0CFFAC1410B | E01 | 28 Dec 2026 | Draft | 0.00 | 0.00 |

The four sample sheets supply 19.00 opening hours. Confirmed suggestions contribute 0.50 + 2.50 = 3.00. Manual entries contribute 6.00 + 1.25 + 5.00 = 12.25. **19.00 + 3.00 + 12.25 = 34.25**. The old records store weekly totals even though the sample material describes Monday work.

### 12.3 Calendar examples

All dates are in 2026. The result column describes generation on a fresh sheet after the source date and end time. Use [the source snapshot](../../../portal/pb02_data.json) for the original values.

| ID | Employee | Date and local time | Activity and project | Result |
|---|---|---|---|---|
| MT01 | E01 | 7 Dec 09:00–09:30 | Daily stand-up · Portal | Accepted, Estimated 0.50 |
| MT02 | E01 | 8 Dec 09:00–10:00 | Client review · Portal | Accepted, overlaps MT03, blank |
| MT03 | E01 | 8 Dec 09:30–11:00 | Sprint planning · Internal | Accepted, overlaps MT02, blank |
| MT04 | E01 | 9 Dec 10:00–11:00 | Design review · Portal | Accepted, Estimated 1.00 |
| MT05 | E01 | 10 Dec 10:00–11:00 | Team catch-up · Portal | Cancelled, excluded |
| MT06 | E01 | 10 Dec 13:00–14:00 | Training · Portal | Declined, excluded |
| MT07 | E01 | 12 Dec 15:00–16:00 | Future workshop · Portal | Accepted, Estimated 1.00 from 16:00 Saturday |
| MT08 | E01 | 11 Dec 09:00–10:00 | Optional sync · Portal | Pending response, excluded |
| MT09 | E02 | 11 Dec 09:00–10:00 | Client update · Mobile | Accepted, Estimated 1.00 |
| MT10 | E03 | 7 Dec 08:00–09:00 | Data review · Analytics | Accepted, Estimated 1.00 |
| MT11 | E03 | 7 Dec 09:00–10:00 | Data planning · Analytics | Accepted, Estimated 1.00 |
| MT12 | E01 | 20 Nov 09:00–10:00 | Prior week review · Portal | Accepted, Estimated 1.00 only in 16–22 November |

### 12.4 Jira examples

| ID | Employee | Date | Activity and project | Activity flag | Worklog and result |
|---|---|---|---|---|---|
| JT01 | E01 | 7 Dec | Build sign-in form · Portal | Yes | 3.00 Logged |
| JT02 | E01 | 7 Dec | Style dashboard · Portal | Yes | Missing, Hours required |
| JT03 | E01 | 8 Dec | Test navigation · Portal | Yes | 2.00 Logged |
| JT04 | E01 | 9 Dec | Fix validation · Portal | No | 8.00 Logged |
| JT05 | E01 | 10 Dec | Export report · Portal | No | 0.00, excluded |
| JT01 | E01 | 11 Dec | Build sign-in form · Portal | Yes | 1.50 Logged on a separate date |
| JT06 | E02 | 11 Dec | Test mobile layout · Mobile | Yes | 4.00 Logged |
| JT07 | E03 | 7 Dec | Check dataset · Analytics | Yes | 5.00 Logged |
| JT08 | E01 | 20 Nov | Review styles · Portal | Yes | 1.00 Logged in the November week |
| JT09 | E02 | 7 Dec | Update navigation · Mobile | Yes | 0.00 with activity, Hours required |
| JT10 | E01 | 13 Dec | Future activity · Portal | Yes | Missing, Hours required from Sunday |

### 12.5 Correct weeks, clocks and expected hours

The main sample week is **Monday 7 to Sunday 13 December 2026**. The review date falls in **14–20 December**, so opening the current week alone will not show the main examples. For the old draft use **23–29 November**. For pending records use **30 November–6 December**. For MT12 and JT08 use **16–22 November**.

| Employee | Monday–Friday schedule | Saturday and Sunday | Selectable demo projects |
|---|---|---|---|
| E01 | 8, 8, 8, 8, 8 | 0, 0 | Internal, Portal |
| E02 | 6, 6, 6, 6, 4 | 0, 0 | Mobile |
| E03 | 7, 7, 7, 7, 7 | 0, 0 | Analytics |

| Employee and state for 7–13 December | Unconfirmed rows | Known suggested hours | Unknown rows | Recorded |
|---|---:|---:|---:|---:|
| E01 fresh draft, workbook clock at noon 12 Dec Colombo | 9 | 16.00 | 3 | 0.00 |
| E01 fresh draft, after the weekend | 11 | 17.00 | 4 | 0.00 |
| E01 current saved draft | 8 | 13.50 | 3 | 10.25 |
| E02 fresh draft, either sample clock | 3 | 5.00 | 1 | 0.00 |
| E02 current saved draft | 3 | 5.00 | 1 | 5.00 |
| E03 fresh draft, either sample clock | 3 | 7.00 | 0 | 0.00 |

E03 currently has no saved sheet for this week. Its fresh result is calculated from eligible sources. A GET therefore shows the absent-sheet notice.

**Why different E01 results are correct.** At the workbook cutoff, Monday 3.50 + Tuesday 2.00 + Wednesday 9.00 + Friday 1.50 = **16.00**. JT02, MT02 and MT03 are blank. After the weekend, MT07 adds one known hour and JT10 adds another blank row. The total becomes **17.00** with four blanks. The portal uses real local time. Selecting 7 December changes the week while the clock continues to show the current time. The fixed noon comparison is a test condition.

**How the local draft reached 10.25.** The stored E01 rows show MT01 confirmed for Portal 0.50, Monday JT01 corrected from Portal 3.00 to Portal 2.50 and JT02 rejected. There is also manual Internal work of 6.00 on Monday and manual Portal work of 1.25 on Tuesday. Monday is 0.50 + 2.50 + 6.00 = **9.00**, one hour over schedule. Tuesday is **1.25**. Weekly recorded time is **10.25**. Remaining suggested hours are 17.00 − 0.50 − 3.00 = **13.50**. The subtraction uses the original suggestion of 3.00. The recorded side uses the final 2.50.

E02's saved 5.00 comes from a manual Mobile entry on Wednesday 9 December. All three suggestions are still unconfirmed. Equal suggested and recorded amounts here come from different work.

### Presenter setup

For an already prepared demonstration copy, the project root is the folder containing `manage.py`. Its Windows virtual environment runs the local site with `.\.venv\Scripts\python.exe manage.py runserver`. The usual address is `http://127.0.0.1:8000/`. This command is provided for the presentation and was not run during the review. A clean setup requires the dependencies in `requirements.txt`, the existing migrations, then `load_demo_data` followed by `load_pb02_data`. A new demo account needs private sign-in access set by authorised staff.

### 12.6 Walkthrough A — show the existing results

Use this route when the current timesheet records should stay as they are. This walkthrough assumes the site is already running. Ordinary website sign-in and sign-out do maintain session and login information. The analysis itself used no real login. If absolutely no database writes are permitted during a presentation, use the report or existing screenshots instead.

1. Open the running portal at [the local sign-in page](http://127.0.0.1:8000/) and use the team's E01 access. Read 18.25 across six sheets.
2. Open TS01 through **View details**. Explain that 6.00 is already pending. Return and open TS04. It has 2.00 hours carried forward.
3. Open **My Timesheet** and preview [the saved sample week](http://127.0.0.1:8000/employee/my-timesheet/?date=2026-12-07). On the review date, **Previous Week** from the current week reaches it too. For a preview, avoid **Load Week**, which can write.
4. Point out the four numbers 8, 13.50, 3 and 10.25. Show Monday's recorded warning, Tuesday's two overlaps, Wednesday's suggested excess, Friday's separate JT01 and Saturday's day-off warning.
5. Open **Edit** on an unresolved suggestion and choose **Cancel**. Open **+ Add work** to show the allowed projects and date range, then **Cancel**. Avoid Confirm, Reject and both save buttons on the shared records.
6. Select **View saved sheet** and compare 10.25 with the dashboard's 18.25. The difference is the two earlier weeks totalling 8.00. Sign out.
7. Use E02 to show 9.00 on the dashboard, 5.00 manual work in the sample week and the Friday capacity warning. E03 shows TS03 and no saved December 7 week. Sign out between accounts.
8. Use M01 to open TS01 and TS02. Show 10.00 pending. Open `/timesheets/TS04/` and `/timesheets/TS03/` to demonstrate the two different reasons for the same denial. Return to the dashboard. Sign out, then use M02 to show TS03 only. Finish by signing out.

### 12.7 Walkthrough B — demonstrate actual saves on a separate fresh demo installation

Use an isolated copy with the merged code, migrations already applied, both demo datasets loaded in order and private access provisioned. Starting E01 hours must be 8.00 with no existing 7 December sheet. Repeating the loaders preserves existing edits and cannot reset the current draft. The following actions are for a later demonstration. They were not performed on the project database.

| Step | Action | Expected observation |
|---:|---|---|
| 1 | Open `/`. Demonstrate a blank sign-in and then sign in correctly as E01. | One generic error, then the employee dashboard with TS01 and TS04. |
| 2 | Open **My Timesheet**. Choose 10 December 2026 and select **Load Week**. | 7–13 December. After the weekend expect 11 suggestions, 17.00 known, four unknown and 0.00 recorded. |
| 3 | Show MT02 and MT03, and JT02. Choose **Edit** on an unknown row and **Cancel**. | Each blank needs an explicit decision. Nothing is saved by cancelling. |
| 4 | **Confirm** MT01. | Recorded **0.50**. The original 0.50 leaves the unconfirmed total. |
| 5 | **Edit** Monday JT01. Select Internal and enter 2.50. Select **Save and confirm**. | Recorded **3.00**. Original Portal 3.00 is still visible. Friday JT01 remains unconfirmed at 1.50. |
| 6 | **Reject** Monday JT02. | It shows Excluded, 0.00. Recorded stays **3.00**. The sheet stays Draft. |
| 7 | Select **+ Add work**. Choose 8 December, Portal and 0. Try **Save entry**. | “Enter hours greater than zero.” Total stays **3.00**. |
| 8 | Correct the same form to 1.25 and select **Save entry** once. | Monday 3.00 + Tuesday 1.25 = **4.25**. Four history lines include one rejected suggestion. |
| 9 | Reload, use **Load Week** twice and inspect **View saved sheet**. | 4.25 persists. After the weekend, eight unconfirmed rows, 13.50 known and three blanks remain. With the workbook clock the corresponding numbers are six, 12.50 and two. |
| 10 | Return to the dashboard, sign out and sign back in. | The employee has 6.00 + 2.00 + 4.25 = **12.25**. Reopen the selected week to verify the decisions. |
| 11 | Sign in as M01. Use **View details** on TS01 and try the employee draft link. | Pending hours stay **10.00**. The new draft is private. There is no approval button. |

**Optional separate examples.** For E01, loading 16–22 November gives MT12 + JT08 = 2.00 proposed. Loading the old TS04 week shows 2.00 opening with no eligible sources. Adding 1.25 once in that isolated exercise gives 3.25, with only 1.25 dated. E02's 23–29 November week provides an empty-source example. E03's 7–13 December week demonstrates meetings touching at 09:00 and 7.00 known against 7.00 capacity. These exercises change the isolated starting state, so show them after the main totals.

## 13. Documentation inventory

The [local documentation index](../../README.md) and the full tree in section 1 show the current organisation. The working `docs/` directory contains **123 files** including 63 Markdown files, 27 PDFs, 15 screenshots, eight spreadsheets, six ZIPs, two CSVs, one text file and one Word report. These counts include local untracked materials. The committed tree has 113 documentation paths.

### 13.1 Where to find each team's material

| Area | PB-01 | PB-02 | PB-03 |
|---|---|---|---|
| BA and requirements | [Requirements and seven ACs](../../PB01/01-Requirements/Requirements.md), [access rules](../../PB01/01-Requirements/Access-Rules.pdf), [sample accounts and sheets](../../PB01/01-Requirements/Sample-Data.xlsx) | [Requirements](../../PB02/01-Requirements/Requirements.md), [business rules and decision page](../../PB02/01-Requirements/PB02-Business-Rules.pdf), [12-sheet workbook](../../PB02/01-Requirements/PB02-Sample-Data.xlsx) | [Requirements and MVP clarifications](../../PB03/01-Requirements/Requirements.md), [BA proposal](../../PB03/01-Requirements/BA/01-Requirements-and-Rules.md), [worked data](../../PB03/01-Requirements/BA/02-Sample-Data.md) |
| Design and diagrams | [Use case](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB01/02-Design/Use-Case.pdf), [activity](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB01/02-Design/Activity-Diagram.pdf), [sequence](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB01/02-Design/Sequence-Diagram.pdf) | [Wireframe](../../PB02/02-Design/PB02-UI-Wireframe.pdf) and [UML](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB02/02-Design/PB02-UML.pdf) covering use case, activity and sequence | [Wireframe](../../PB03/02-Design/BA/03-Wireframe.md) and [editable Mermaid use case, activity and sequence](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB03/02-Design/BA/04-Diagrams.md) |
| Developers | [Stage 07 review](../../PB01) includes architecture, dictionary, implementation notes, traceability, test report, review and demo, viva, AI log and Word report | Source guides, [Stage 06 report](../../PB02/04-Testing/Reports/Stage-06-Developer-Test-Report.md) and [UI evidence](../../PB02/04-Testing/Reports/Stage-05-Screenshots). Separate developer pack in the stash. | [14 developer documents](../../PB03) cover architecture, logic, design, dictionary, calculation, access, implementation, testing, traceability, limitations, demo, Git, overview and AI use. [Progress](../../PB03/04-Testing/Reports/Development-Progress.md) and [completion](../../PB03/04-Testing/Reports/Completion-Report.md) give the historical record. |
| QA | [Manual checks](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB01/04-Testing/QA-Checks.csv), [developer results](../../PB01/04-Testing/Developer-Test-Report.md) and [traceability](../../PB01/03-Development/Traceability.md) | Workbook QA01–QA14, UI screenshots and developer regression report. The separate 22-case handover is in the stash. | [QA handover](../../PB03/04-Testing/QA-Handover) includes setup, functional requirements, criteria, rules, sample data, scenarios, expected results, regression, defect template, sign-off and instructions. [Manual evidence folder](../../PB03/04-Testing/Reports) also includes the developer workbook and images. |
| Scrum Master | Review and demo includes a team checklist and suggested Jira update. No dedicated current tracker found. | Stage table and named reviewers in the requirements. No dedicated current tracker found. | [Sprint tracker](../../PB03/01-Requirements/Scrum-Master/01-Sprint-Tracker.md) assigns responsibilities and lists closure evidence. It still says Draft or Pending for earlier stages. |
| Learning and archives | Study materials include a quick start and stages 02, 03, 04, 05 and 06A. [Archive](../PB01/Archive) preserves a shorter guide and review drafts. | Study materials include a quick start and stages 02–05 as PDFs and Markdown. Stage 06 is under Reports. | Study materials include a quick start and stages 01–07 as PDFs and Markdown. [Archive](../PB03/Archive) preserves the early plan, analysis, database report, developer and QA drafts. |

### 13.2 Packages and gaps

- Combined study ZIP contains 56 members. The individual PB-01, PB-02 and PB-03 study packs have 18, 14 and 23 members. These study packs contain selected materials.
- The [PB-03 developer package](../../PB03/04-Testing/Reports/Handovers/PB03-Developer-Documents.zip) contains 14 files and the [QA package](../../PB03/04-Testing/Reports/Handovers/PB03-QA-Handover.zip) contains 11. All six ZIP integrity checks passed. The two handover packages matched the corresponding named local documents after normalising line endings. The check establishes file consistency only.
- The [root README](../../../README.md) still describes the PB-01 branch, read-only scope, a 57-test baseline and only the first loader. Following it literally would omit the new employee workflow. It needs the merged revision, both datasets, account preparation, current demo dates, 178-test baseline and limitations.
- PB-02's Stage 07 final guide and its Developer-Documents and QA-Handover folders are absent from the checkout and fetched main. The stash contains copies. The original editable `PB02-UML.drawio` is also missing. The PDF remains available.
- The proposal and progress files contain historical statements such as “pending merge”, earlier database counts and earlier branch tips. The Git graph and read-only database snapshot supersede them for current status. PB-03's archived Q17 reopening example and proposed 24-hour cap differ from the later MVP instructions.
- No standalone original PB-04 or PB-05 requirements, team-wide signed backlog, completed approval record, final cross-item test certificate, current release checklist with outcomes or recorded Jira closure was verified. The original external scenario and merged backlog referenced by PB-02 were not available as standalone source files here.
- Locally reorganised paths will not automatically appear on teammates' machines. When sharing the report, keep the reviewed supporting files together or reconcile the local links with the merged paths first.

## 14. Current project status

### 14.1 Readiness at a glance

| Item | What is demonstrable | Tests in this run | Fetched main | Acceptance evidence |
|---|---|---:|---|---|
| PB-01 · Centralised system | Role sign-in, protected dashboards and details, sign-out | 57 passed | PRs #1 and #2 merged | Independent checks open |
| PB-02 · Automatic suggestions | Weekly drafts, identifiable sample activities and warnings | 67 passed | PR #3 merged | Business rule review and independent QA open |
| PB-03 · Employee decisions | Confirm, edit and confirm, reject, manual entry, history and saved totals | 54 passed | PR #4 merged | BA and independent QA pending |
| PB-04 · Manager approval | Existing pending list and read-only sheet summary support future work | No dedicated implementation tests found | No separate merge found | Detailed requirements and acceptance unverified |
| PB-05 · Reporting | Existing dashboard totals and saved data support future work | No dedicated implementation tests found | No separate merge found | Detailed requirements and acceptance unverified |

### 14.2 PB-01 — Centralised system

**Original requirement.** [AC-01–AC-07](../../PB01/01-Requirements/Requirements.md) cover valid sign-in, employee ownership, direct-report pending visibility, consistent link restrictions, a shared error, persistence and session privacy.

**Implemented.** All seven have supporting code and automated evidence. There is one centrally configured database per server, separate provisioning, exclusive profiles, protected dashboards, direct-link checks, logout and a saved detail page. Later items extend employee access with draft editing.

**Partial, missing or risky.** The manual requirement that Back never briefly reveals private information still needs confirmation across browsers. No specific unresolved PB-01 functional defect was established in this run. Development settings and staff maintenance are deployment risks. Production readiness is unverified.

**Remaining work.** Run the 28 independent checks against the chosen build, verify account switching, shared data and restart behaviour, update the root setup guide and record the business acceptance decision.

### 14.3 PB-02 — Automatic timesheet suggestions

**Original requirement.** [AC-01–AC-03](../../PB02/01-Requirements/Requirements.md) require the correct employee and selected week, an identifiable source for each suggestion and the use of sample Calendar and Jira inputs. Live integration is outside these criteria.

**Implemented.** The three core behaviours are supported. BR-01–BR-10 are reflected in employee checks, local week boundaries, one draft, meeting and task rules, overlap warnings, capacity checks, refresh, grouped display and separation of suggested and recorded time.

**Partial, missing or risky.** The BA decision page still requests decisions on blank Jira hours, resolving both overlapping durations and employee-specific capacity. Invalid meeting intervals are rejected at entry. There is no employee-facing correction list. A forced generated-reference collision previously returned HTTP 500. The Stage 07 handover is missing from the shared tree.

**Remaining work.** Fix and retest reference collision handling, agree the three business rules, verify both clock examples, review the missing documentation and run the workbook and supplementary QA cases.

### 14.4 PB-03 — Employee timesheet decisions

**Original requirement.** [R01–R10](../../PB03/01-Requirements/Requirements.md) and [AC1–AC8](../../PB03/01-Requirements/BA/01-Requirements-and-Rules.md) describe correcting, confirming, excluding and manually entering work while preserving accuracy, ownership and saved decisions.

| Requirements | Implementation and evidence | Qualification |
|---|---|---|
| R01–R03 · Confirm, edit hours and project | Direct confirmation and explicit Save and confirm preserve original source values. Decision and UI tests cover both. | Project selection uses source names. A formal assignment register is missing. |
| R04–R05 · Reject and add manual work | Rejected rows persist at zero. Dated manual work can be saved even in an empty draft. | No reopen, saved manual edit, description, delete or reason field. These are outside the current MVP instructions or undecided. |
| R06–R07 · Validation and totals | Form rules, rollback, opening balance, separate sums, reconciliation and 168-hour limit are implemented. | No extra daily cap. Older hours have no allocated date. An inconsistent total blocks further work. |
| R08–R10 · Persistence, duplicates and ownership | Reviewed rows survive refresh. Repeat saves, row membership, locked states, CSRF and ownership are tested. | Manual save IDs distinguish retries. They cannot establish whether separate intentional forms describe the same real activity. |

**Decisions and defects.** D1 uses explicit confirmation. D2 uses positive two-place input and the weekly limit. D3 excludes reopening. D4 protects a single save while allowing deliberate new entries. These are current implementation instructions. Formal BA sign-off is unverified. **D5, the path to submission, remains open.** The earlier simultaneous-save defect has passing regression tests. Persistent SQLite locks and the inherited PB-02 reference issue remain risks.

**Remaining work.** Complete the 56 independent scenarios, review the 29-case regression subset after fixes, record BA decisions and define corrections, dates, older work, project assignments and submission ownership.

### 14.5 PB-04 — Manager approval

**Original requirement available.** [PB-03 requirements](../../PB03/01-Requirements/Requirements.md) name manager approval as PB-04. A complete original story, rejection policy and acceptance criteria were not found. The team should confirm the exact expected scope.

**Supporting work.** Pending, approved and rejected status values exist. Direct managers already have a filtered list and can read a weekly summary. Employee views are read-only when the sheet is no longer Draft.

**Missing and unverified.** No employee-to-manager submission path, manager action form, approval endpoint, recorded reviewer decision or return-to-employee workflow was found. Admin status editing does not provide these functions. Existing access tests verify the read-only boundary. There is no dedicated PB-04 branch, merge, test suite or verified defect list in the visible evidence.

**Remaining work.** Resolve D5, agree who may act and what the reviewer must see, then define transitions, correction rules, decision evidence and access tests. Treat reason fields or notifications as proposals until agreed.

### 14.6 PB-05 — Reporting

**Original requirement available.** PB-03 identifies PB-05 as reporting. No primary PB-05 brief was available to establish intended readers, filters, date ranges, approved statuses, output formats or acceptance criteria.

**Supporting work.** The portal already sums visible weekly balances and calculates recorded and suggested time by day. It stores some project and source data. These are useful inputs for a future report.

**Missing and unverified.** There is no dedicated report page, report query route, export button or PB-05-specific model or test suite. The sample Jira title “Export report” is task data. No PB-05 branch, merge, approval or confirmed defect list was found.

**Remaining work.** Ask the BA to define the audience, permitted records and reporting period. Specify how to handle undated opening time and which statuses count. Agree on examples and privacy checks before choosing screens or file formats.

## 15. Next development steps

### Before the Sprint 1 demonstration

| Priority | Suggested lead | Action and evidence of completion |
|---|---|---|
| 1 | Scrum Master and developer | Record `789deac` as the verified remote main snapshot with PR #4. Confirm the presentation environment contains PB-03. The current local `main` ends at PB-02. Preserve local documentation work separately during any later update. |
| 2 | Developer and presenter | Choose walkthrough A or B in section 12. Confirm sample IDs are available privately, the server is using the intended database and the target week is 7–13 December 2026. Check the starting totals before presenting. |
| 3 | BA | Record decisions for missing time, overlaps and capacity. Reconcile D1–D4 with the current MVP and assign an owner for D5. Specify whether PB-04 and PB-05 are required for Sprint 1 acceptance. |
| 4 | Developer | Address the known reference collision and add an isolated regression test. Decide how to handle a staff-adjusted mismatch and employees with no available project. |
| 5 | Independent QA | Use a clean, isolated build for the pending checks. Capture the exact commit, browser, device, date, clock, sample state, result, evidence and retest outcome. Keep developer checks separate. |
| 6 | Documentation owner | Update the root guide and Scrum status, compare the stash pack with current work, review the local file moves and ensure teammates can open the shared evidence. |
| 7 | Whole team | Rehearse the 4.25 calculation, show draft privacy and a 403, explain why E01 can have 10.25 locally, and say clearly where the workflow ends. Record unresolved scope and obtain the actual QA and BA decisions. |

### Dependencies and proposed development order

```text
PB-01  identity, assignment, ownership and weekly storage
  ↓
PB-02  select a week, create a draft and generate possible work
  ↓
PB-03  decide what counts and maintain the recorded balance
  ↓
D5     agree who submits, what makes a week ready and what becomes locked
  ↓
PB-04  implement and test the authorised manager decision
  ↓
PB-05  report the agreed records, periods, totals and access boundaries
```

Reporting requirements can be discussed immediately. If the report must include only approved work, it depends on PB-04. A report of draft or recorded time could use PB-03 data once the team agrees on access and the meaning of each total.

1. **Define submission before building approval.** Agree whether unresolved suggestions, warnings, zero hours or a mismatched balance prevent submission. Define who can submit, when ownership is checked, what gets locked, and how a returned week can be corrected.
2. **Implement approved transitions with evidence.** Once agreed, test the complete sequence from employee draft to pending review and manager outcome. Include repeat clicks, changed assignments, the wrong manager and two people acting on the same week.
3. **Define trustworthy reporting totals.** Specify whether reports use submitted, approved or all recorded time. Keep suggestions out of recorded totals. Decide how weekly opening balances appear when a report groups by day or project.
4. **Strengthen reliability before broader use.** Address development settings, session policy, data retention, sustained database contention and the correction process. Re-run the existing regression suite and new tests on the agreed release candidate.
5. **Close the evidence gap.** Update the tracker with real results, outstanding defects, owner, target date and business decision. A merge confirms integration. Only the named reviewers can supply their acceptance decisions.

### Suggested closing statement for the presentation

> We have implemented protected access, weekly suggestions and employee decisions. The portal keeps possible work separate from recorded hours, preserves older balances and restricts managers to pending sheets from their own team. All 178 automated tests passed in the reviewed build. Independent QA and business acceptance are still open. Our next decision is how a completed draft reaches a manager.

---

**Review boundary.** The only new project file produced for this request is `Complete-Project-Analysis.md`. The requested Git fetch refreshed remote-tracking metadata. No branch switch, staging, commit, push, merge, stash application, application edit, migration creation or change to the project database was made. Test data was confined to Django's temporary in-memory database. No credentials are included.
