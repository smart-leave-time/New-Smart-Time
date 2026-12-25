# PB-01 requirements traceability

[Requirements.md](../01-Requirements/Requirements.md) defines seven Sprint 1 acceptance criteria (AC-01 to AC-07). AC-08 is a Sprint 1 fix added in December 2026, see the end of this file. The ten rules below come from the final Sprint 1 review. Paths are relative to `portal/` unless marked otherwise. Test names were checked against the source. See the [test report](../04-Testing/Developer-Test-Report.md) for the executed suite. [The test sheet](../Test-Cases/QA-Test-Cases-PB-01-Sign-in-and-dashboards.xlsx) is a separate record for independent observations.

| Rule | Acceptance link | Implementation | Automated evidence | Manual check |
| --- | --- | --- | --- | --- |
| R01 Individual accounts | AC-01 | `models.py` Profile.user, `forms.py` SignInForm.confirm_login_allowed and portal_role, `views.py` sign_in | `test_auth.py` test_role_redirects_and_dashboard_details and test_conflicting_profiles | QA-02 |
| R02 Admin provisioning | AC-01 prerequisite | `config/urls.py` admin.site.urls, Django UserAdmin, `admin.py` ManagerAdmin and EmployeeAdmin, `urls.py` urlpatterns | `test_acceptance.py` test_admin_account_creation_and_no_public_signup and `test_auth.py` test_admin_without_profile_can_only_use_admin | QA-01 |
| R03 One assigned manager | AC-03 | `models.py` EmployeeProfile.manager and Profile.clean, `migrations/0002_sqlite_integrity.py` guards | `tests.py` test_required_manager_and_protection and test_reporting_and_ownership | QA-06 |
| R04 Own sheets, including drafts | AC-02 | `permissions.py` visible_timesheets, `views.py` dashboard and timesheet_detail | `test_access.py` test_employee_sees_own_pending_and_draft and test_employee_sees_own_approved_and_rejected, `test_auth.py` test_wrong_role_and_cache_headers | QA-03 to QA-05 |
| R05 Direct reports and pending status | AC-03 | `permissions.py` visible_timesheets, `views.py` dashboard | `test_access.py` test_manager_pending_only, test_manager_cannot_open_other_team and test_manager_cannot_open_draft, `test_dashboard.py` test_multiple_weeks_count_one_employee_once | QA-07 and QA-08 |
| R06 Protected URLs and generic denial | AC-02, AC-04, AC-07 | `views.py` dashboard and timesheet_detail, `templates/portal/access_denied.html` | `test_access.py` test_unknown_and_forbidden_are_indistinguishable and test_anonymous_and_signed_out_detail, `test_acceptance.py` test_workbook_access_matrix | QA-09 to QA-11 |
| R07 Centralized storage | Data and scope, supports AC-01 through AC-07, especially AC-06 | `config/settings.py` DATABASES, `models.py` Timesheet, `permissions.py` visible_timesheets | `test_acceptance.py` test_workbook_access_matrix exercises shared fixtures indirectly. Direct configuration evidence comes from inspecting the single database alias. No dedicated two-browser test. | QA-16 and QA-17 |
| R08 Same error for invalid input | AC-05 | `forms.py` SignInForm, `views.py` sign_in, `templates/portal/sign_in.html` | `test_auth.py` test_invalid_credentials_and_blank_fields calls assert_rejected, test_inactive_user, `test_acceptance.py` test_shared_error_for_both_inputs | QA-19 to QA-23 |
| R09 Persistence | AC-06 | `views.py` sign_in, sign_out and timesheet_detail, `management/commands/load_demo_data.py` Command.handle | `test_acceptance.py` test_saved_link_after_account_switch, `tests.py` test_reload_preserves_edits and test_workbook_accounts_and_repeated_imports | QA-12 and QA-13 |
| R10 End session and protect history | AC-07 | `views.py` sign_out and never_cache, `templates/portal/workspace.html`, `static/portal/portal.js` pagehide and pageshow | `test_auth.py` test_logout_invalidates_session_and_disallows_get and test_csrf_required_for_sign_in_and_sign_out, `test_access.py` test_permitted_detail_fields_and_cache | QA-14 and QA-15 |

## Added on 20 December 2026

| Rule | Backlog criterion | Implementation | Automated evidence | Manual check |
| --- | --- | --- | --- | --- |
| R11 Same page for every refused timesheet action | AC-04 | `views.py` week_denied, used by record_work and send_for_review | `test_sprint1_views.py` DeniedEntryTests | QA-09 |
| R12 Dates in Sri Lanka time | Supports AC-06 | `timesheet_detail.html` shows Created and Last updated in Asia/Colombo | `test_sprint1_dates.py` DetailDateTests and `test_dashboard.py` | QA-11 |

Job type, leave balance, leave rules and holidays (the third backlog criterion) are not part of this baseline. They were moved to Sprint 2 (PB-07), provisionally, and the work is kept on `feature/pb07-leave-data`.

The complete matrix for all features is [Requirements-Traceability.xlsx](../../Sprint-1-Review/Requirements-Traceability.xlsx).

## Exact expectations

- **AC-04**. A wrong dashboard returns HTTP 403 plain text. Missing and forbidden detail references share an HTTP 403 page with the heading **Access denied.** Signed-out visits to private pages redirect to sign-in.
- **AC-05**. The exact visible text is **Invalid user ID or password.** No authenticated session starts. The earlier worksheet and Word report used “account ID”. The latest requirement, rules PDF, sign-in template and test assertion agree.
- **AC-06 and AC-07**. A test client can compare saved rows after switching accounts. A server restart, a browser history restore and a visual check for brief exposure require additional observations.
- QA-18 and QA-24 to QA-28 supplement the criteria with keyboard and responsive checks. Admin provisioning is a project rule. AC-01 itself describes sign-in. The centralized database is specified under Data and scope rather than a separate eighth criterion.

## Sprint 1 fix, added December 2026 (23 December 2026)

| Rule | Criterion | Implementation | Automated evidence | Manual check |
| --- | --- | --- | --- | --- |
| R13 Lock sign-in after five wrong passwords | AC-08 | `lockout.py` LockoutFormMixin, reserve_try and clear_tries, `forms.py` SignInForm and AdminSignInForm, `admin.py` admin.site.login_form, `models.py` SignInAttempt, `migrations/0019_sign_in_attempts.py`, `templates/portal/sign_in.html` | `test_sign_in_lockout.py` SignInLockoutTests, AdminSignInLockoutTests and SimultaneousSignInTests | Not yet in the QA workbook. See [Review-and-demo](../04-Testing/Review-and-demo.md) |
| R14 Change your own password | AC-09 | `passwords.py` ChangePassword and ChangePasswordForm, `templates/portal/password_change.html` | `test_passwords.py` ChangePasswordTests | Not run |
| R15 Reset a forgotten password | AC-10 | `passwords.py` ForgottenPassword and SetForgottenPassword, `config/settings.py` email settings, `console_email.py`, `templates/portal/password_reset*` | `test_passwords.py` ResetPasswordTests | Not run |

- **AC-08**. The exact lock text is **Too many failed sign-in attempts. Try again in 15 minutes.** It is identical for an existing and an unknown ID (`test_locked_page_is_identical_for_a_real_and_an_unknown_id`). AC-05 is unchanged for a wrong password before the lock.
