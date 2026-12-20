# PB-11 developer test report

**16 December 2026 · Developer verification passed · Independent QA pending**

Local working tree on `feature/pb11-project-setup` over `920804c` (docs reorganisation on top of `main` at `789deac`). Windows, Python 3.14.6, Django 6.0.11, SQLite. Test writes ran in Django's separate test database. The local database received migration 0006 and the PB-11 sample projects only.

## Reproduce the checks

| Command | Result |
| --- | --- |
| `python manage.py check` | 0 issues |
| `python manage.py makemigrations --check --dry-run` | No changes detected |
| `python manage.py migrate` | Applied `portal.0006_pb11_projects` |
| `python manage.py migrate --check` | Silent, exit 0 |
| `python manage.py test` | **229 passed** in 23.9 s (178 before PB-11) |
| `python manage.py load_demo_data` twice on a fresh database | First run: 9 PB-01 and 16 PB-11 records. Second run: 0 and 0. |

| Suite | Count | What was checked |
| --- | ---: | --- |
| Existing PB-01 to PB-03 | 178 | Unchanged and passing |
| `portal.test_pb11_models` | 16 | Sample data and re-run, admin, IDs, name, date, status, link, hours and team rules, completed projects in model and SQLite, capacity |
| `portal.test_pb11_access` | 11 | `visible_projects`, `managed_project`, wrong role, other manager, unknown ID, signed out, POST and CSRF, navigation |
| `portal.test_pb11_views` | 24 | List with dates, create, edit, invalid create and edit input, detail sections, add items, capacity warnings, completed project pages, Jira load, employee page |

## Acceptance criteria coverage

| AC | Tests |
| --- | --- |
| AC1 Project record | `ProjectRecordTests.test_generated_ids_continue_the_sequence`, `test_name_is_unique_ignoring_case`, `test_dates_status_and_name_rules`, `ManagerProjectTests.test_create_project` |
| AC2 Work environments | `ProjectRecordTests.test_environment_type_link_and_duplicate`, `ManagerProjectTests.test_add_environment_and_task`, `test_invalid_items_show_errors_and_save_nothing` |
| AC3 Team assignments | `ProjectRecordTests.test_assignment_unique_hours_and_team`, `CapacityWarningTests.test_assigning_again_updates_role_hours_and_status`, `ManagerProjectTests.test_invalid_items_show_errors_and_save_nothing` |
| AC4 Tasks | `ProjectRecordTests.test_task_key_and_assignee_must_be_on_team`, `ManagerProjectTests.test_add_environment_and_task`, `test_invalid_items_show_errors_and_save_nothing` |
| AC5 Manager list | `ManagerProjectTests.test_list_shows_own_projects_with_team_and_tasks`, `VisibleProjectTests.test_manager_sees_only_managed_projects`, `ProjectPageAccessTests.test_navigation_links_by_role` |
| AC6 Create and edit | `ManagerProjectTests.test_create_project`, `test_invalid_project_keeps_input_and_saves_nothing`, `test_invalid_edit_keeps_input_and_saves_nothing`, `test_edit_project_keeps_id_and_manager`, `ProjectRecordTests.test_project_keeps_id_and_manager` |
| AC7 Project detail | `ManagerProjectTests.test_detail_shows_three_sections_with_forms`, `test_add_environment_and_task`, `JiraTaskTests.test_task_counts_by_status` |
| AC8 Capacity warning | `CapacityWarningTests` (4 tests), `CapacityTests` (3 tests) |
| AC9 Completed read-only | `CompletedProjectTests` (2 tests), `CompletedProjectPageTests` (2 tests) |
| AC10 Load Jira tasks | `JiraTaskTests` (7 tests, including `test_title_comes_from_latest_activity`) |
| AC11 Employee view | `EmployeeProjectTests` (3 tests), `VisibleProjectTests.test_employee_sees_only_active_assignments` |
| AC12 Access | `VisibleProjectTests.test_no_projects_without_a_valid_role`, `test_managed_project_only_for_its_manager`, `ProjectPageAccessTests` (7 tests) |
| AC13 Sample data | `SampleProjectTests.test_demo_projects_assignments_and_environments`, `test_demo_data_twice_creates_nothing`, `test_demo_data_keeps_manager_edits` |

## Defects found and fixed during development

| Finding | Fix |
| --- | --- |
| Adding migration 0006 made two PB-03 concurrency tests fail with `no such table: portal_project`. `StorageMigrationTests` left the test database at 0005. | Added a cleanup in that test that migrates back to the latest migration. Its assertions are unchanged. |
| Loading Jira tasks on a completed project redirected to `#tasks`, below the read-only message. | The view now refuses before loading and returns to the top of the page, like the other writes. |

## Verification pass

A requirement-by-requirement review found no missing behaviour. Three acceptance details were implemented but not asserted directly, so tests were added: list dates (AC5), invalid edit input (AC6) and the title of the latest Jira activity (AC10). Compared with `main`, the only lines removed from existing files are import lines that were widened and the PB-01 denial sentence, which is now the default branch of an `if`.

## Reassessment fixes (18 December 2026)

Branch `fix/pb11-reassessment` over `7bbd17c`. The seven defects N01 to N07 and their fixes are listed in the [implementation notes](../03-Development/Implementation-Notes.md#reassessment-fixes-18-december-2026).

| Check | Result |
| --- | --- |
| `python manage.py check` | 0 issues |
| `python manage.py makemigrations --check --dry-run` | No changes detected |
| `python manage.py test` | **334 passed** (314 before the fixes plus 20 in `portal.test_pb11_fixes`) |
| New tests on the code before the fixes | 16 of 20 fail, one or more per defect. The other 4 guard behaviour that must keep working: open projects and their items can still be deleted, other link schemes are still refused, and case-only renames give no warning. |
| Two browser sessions saving at the same moment, 25 rounds against a threaded server | Before: 23 of 61 PB-11 saves returned HTTP 500 and were lost. After: 152 of 152 saved, 0 errors. |
| Layout at 320, 360, 375, 390, 414, 768, 1024 and 1366 px | No overflow and no script errors. The over-capacity hours no longer break inside words. |
| Migration 0009 on a fresh database and on a copy of the project database | Adds 6 triggers and replaces 1 (46 in total). Integrity ok, no foreign key errors, no rows changed, `check_records` clean. Reversing restores the 0008 triggers exactly. |

The project database itself was not migrated. Run `python manage.py migrate` to apply 0009.

## Sprint 1 review (20 December 2026)

Ten new tests cover the corrections: eight in `InactiveMemberTests` (`portal/test_sprint1_inactive_members.py`) and two in `UnidentifiedJiraWorkTests` (`portal/test_sprint1_jira_matching.py`). Six of them fail on the code before the corrections. The other four check behaviour that must keep working.

Three older tests were adjusted. In `test_pb11_views.py` and `test_pre_pb04_projects.py` the extra Jira records now have a project ID. In `test_pb11_name_reuse.py` one test now expects the new rule: two records without an ID are loaded only after the ID is added.

All results are in the [regression test report](../../Sprint-1-Review/Regression-Test-Report.md).

## Not covered

No browser automation or screenshots in this pass. Layout was written against the existing responsive table and form styles. Check the project pages at 375 px and 1366 px during QA.
