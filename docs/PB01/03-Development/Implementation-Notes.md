# PB-01 implementation notes

## File map

| Path | What to explain |
| --- | --- |
| `manage.py`, `config/settings.py` | Start management commands and configure the local project. See [architecture](Architecture-and-Technology.md). |
| `config/urls.py`, `portal/urls.py` | Mount admin and route portal requests using the `portal` namespace. |
| `config/asgi.py`, `config/wsgi.py` | Expose application objects for compatible web servers. |
| `portal/apps.py`, package `__init__.py` files | Register PortalConfig and organize Python packages. |
| `portal/models.py`, `portal/migrations/` | Define profiles, status choices, sheets and database integrity. See the [dictionary](Data-Dictionary.md). |
| `portal/lockout.py` | Sprint 1 fix, added December 2026. Counts wrong passwords per user ID and locks sign-in for 15 minutes. See [Sign-in lockout](#sign-in-lockout-sprint-1-fix). |
| `portal/admin.py` | ProfileAdmin.get_readonly_fields locks profile codes and user links on edits. ManagerAdmin and EmployeeAdmin add search and filters. TimesheetAdmin is view-only, because it reuses ViewOnlyAdmin. |
| `portal/forms.py`, `portal/permissions.py`, `portal/views.py` | Validate identity, choose permitted rows and prepare responses. |
| `portal/templates/portal/`, `portal/static/portal/` | Build the page, style it in portal.css and add small browser interactions in portal.js. |
| `portal/management/commands/load_demo_data.py` | Insert missing demo rows safely in one transaction. |
| `portal/tests.py`, `portal/test_*.py` | Exercise the five areas in the [test report](../04-Testing/Developer-Test-Report.md). |
| `requirements.txt`, `.gitignore`, `.gitattributes` | Pin dependencies, exclude local environments and data, and preserve PDF bytes. |

## Routing

| URL | Name | Method | Handler |
| --- | --- | --- | --- |
| `/` | `portal:sign_in` | GET, POST | `sign_in` |
| `/employee/` | `portal:employee` | GET, HEAD | `dashboard` with role employee |
| `/manager/` | `portal:manager` | GET, HEAD | `dashboard` with role manager |
| `/timesheets/<str:timesheet_id>/` | `portal:timesheet_detail` | GET, HEAD | `timesheet_detail` |
| `/sign-out/` | `portal:sign_out` | POST | `sign_out` |
| `/admin/` | `admin:index` and admin subroutes | Depends on admin view | `admin.site.urls` |

## From account to session

1. A GET displays `sign_in.html`. A POST binds `request.POST` to `SignInForm`, including an empty submission. The User ID field is Django's username. Demo usernames match profile codes by convention.
2. Django's `AuthenticationForm` checks credentials. `confirm_login_allowed` calls its parent and checks `portal_role(user)`. Two equal profile-presence flags mean either neither profile or both. The function returns no role. Inactive accounts also fail sign-in.
3. On failure the template renders **Invalid user ID or password.** once. Both fields reference `sign-in-error`. `novalidate` lets the server supply a consistent message.
4. On success `login()` creates the authenticated session. The role selects the named redirect. An already signed-in user with a valid profile goes directly to the correct dashboard.

## Sign-in lockout (Sprint 1 fix)

Sprint 1 fix, added December 2026. It is not part of the original Sprint 1 baseline.

- **Both doors share it.** `SignInForm` and `AdminSignInForm` (a subclass of Django's `AdminAuthenticationForm`, so the staff check stays) both start with `LockoutFormMixin`. `portal/admin.py` sets `admin.site.login_form` to the second one. One count per user ID covers both pages.
- **Order of one attempt.** (1) A short transaction, started with `write_lock()`, deletes every expired row, refuses the attempt if the ID is locked, and otherwise records the try. (2) The password is checked with no transaction open. (3) After a successful sign-in a second short transaction deletes the row.
- **Why record first.** SQLite lets one writer in at a time, so tries are numbered one by one. The 6th request at the same moment sees the lock and never reaches the password check. At most 5 passwords are checked, however many requests arrive together. `test_many_requests_at_once_get_at_most_five_password_checks` sends 20 at once.
- **Rules.** The 5th try sets `locked_until` to 15 minutes later. A try during a lock changes nothing, so it cannot extend the lock. A row is expired when its lock has ended, or when it has no lock and the last try was 15 minutes ago or more. Every attempt, including a refused one, deletes all expired rows. Blank fields are form errors and are not counted.
- **No leak.** The row belongs to the typed ID, real or not, so the locked page is the same for both. Wrong passwords keep the one message **Invalid user ID or password.** The locked page shows **Too many failed sign-in attempts. Try again in 15 minutes.** instead, once.
- **Busy database.** The same six tries with short waits as the other pages. If SQLite stays busy the attempt is refused with **Sign-in is busy. Try again in a moment.** and no password is checked.
- **Known limits.** Anyone who knows an ID can lock that person out for 15 minutes. Locking by IP address is not used because the deployment guide says not to trust proxy headers. Random IDs create rows, but each attempt deletes the expired ones.

## One rule for lists and saved links

`login_required` redirects signed-out visitors to `/`. The dashboard checks the requested role on every visit. Pages that only one role may open use `@role_required("employee")` or `@role_required("manager")`, so the check is written once. A wrong dashboard returns plain-text HTTP 403 with **Access denied.** The detail view uses the same filtered QuerySet as the dashboard.

- `visible_timesheets(user)` returns no records for anonymous, inactive or invalid-profile users. Employees get `employee=user.employeeprofile` across every status.
- Managers need both `employee__manager=user.managerprofile` and `status=TimesheetStatus.PENDING`. The double underscore follows the relationship to the employee's current manager.
- `timesheet_detail` then filters by `timesheet_id` and calls `first()`. A missing or inaccessible sheet gets `access_denied.html` with HTTP 403 and no record details. A permitted response passes `sheet` and `week_end` to `timesheet_detail.html`.

## From database rows to HTML

`dashboard` uses `select_related("employee__user")` for employee names and orders by newest `week_start` then `timesheet_id`. It adds six days to each Monday for Sunday. `render` sends a dictionary containing `timesheets`, `record_count`, `total_hours`, `summary`, `role`, `code` and `name`. The welcome name falls back to username.

The row count is the list length. Hours sum from `Decimal("0.00")` across all visible weeks. Employee `pending_count` and `draft_count` count matching rows. Manager `employee_count` counts distinct employee primary keys in the pending list. Two weeks for one person count once. An empty list gives zeros and a role-specific message.

`dashboard.html` extends `workspace.html`, which extends `base.html`. A loop builds one row per sheet. `metric.html` and `status.html` render cards and badges. `brand.html`, `icon.html` and `back.html` reuse common elements. The template formats hours to two decimal places and builds links using the sheet code.

Ravi sees TS01 and TS04 for 6 + 2 = 8 hours. Anu sees TS01 and TS02 for 6 + 4 = 10 hours. Maya reports to Anu, while Ravi's draft remains private.

## Loading and signing out

`Command.handle` uses `transaction.atomic`. Managers are loaded before employees. `get_or_create` and `partial(new_account, ...)` defer account creation until a profile is missing. `check_account` rejects mismatched usernames. An existing sheet code is skipped. A missing code with an occupied employee-week raises CommandError and rolls back that run. Values are embedded in Python and mirror the workbook's Monday hours.

The dashboard sign-out form uses POST and a CSRF token. `sign_out` calls `logout` and redirects to sign-in. `never_cache` sets response headers. JavaScript hides private content on pagehide and requests a reload on a persisted pageshow. The browser must still be tested. Its password toggle only changes input visibility.
