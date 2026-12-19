# Validation and access rules

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.0 · 19 December 2026

This document shows where each rule is enforced. The rules themselves are in [Business rules](../01-Business-Analyst/Business-Rules.md) and [Access rules](../01-Business-Analyst/Access-Rules.md).

## 1. Validation of sample records

| Rule | Code | Result |
| --- | --- | --- |
| The file is valid JSON with the expected groups | `read_sample_file` | The whole run fails |
| ID, summary and employee are text and not blank | `text` | Invalid |
| The time is real and has a time zone | `event_time` | Invalid |
| Test counts are whole numbers, 0 or more | `whole_number` | Invalid. `true`, `"12"` and `1.5` are refused |
| ID at most 64 and summary at most 200 characters | Model field, checked by `full_clean` | Invalid |
| The file holds only commits and test runs | `file_activity` | Invalid |

## 2. Rules at three levels

| Rule | Service | Model `clean` | Database |
| --- | --- | --- | --- |
| Employee is active on the team | `check_team` | Yes | `pb12_activity_insert` |
| Project is open | `check_team` | Yes | `pb12_activity_insert`, `pb12_activity_delete` |
| Activity type fits the environment | `file_activity`, `pb02_activity` | Yes | `pb12_activity_insert` |
| PB02 record belongs to the employee | By design | Yes | `pb12_activity_insert` |
| Each activity once | `saved`, `project_activity` | Yes | Unique constraint and one-to-one links |
| Saved activity never changes | Never updates | Yes | `pb12_activity_update` |
| Environment keeps its identity | Not needed | `WorkEnvironment.clean` | `pb12_environment_update` |
| Run counts add up | Counts each record once | Yes | `run_counts_add_up` |

The model gives a clear message. The database is the last protection.

## 3. Access checks for each request

| Order | Check | Code | Refused with |
| ---: | --- | --- | --- |
| 1 | Signed in | `role_required("manager")` | Redirect to sign-in |
| 2 | Account is a manager | `role_required("manager")` | 403 |
| 3 | Correct method | `require_safe` or `require_POST` | 405 |
| 4 | Valid CSRF token, for POST | Django middleware | 403 |
| 5 | Project belongs to this manager | `managed_project` | 403, the same page as for an unknown ID |
| 6 | Project is open, for collecting | `project_collect` | "Completed projects are read-only." |

`role_required` also tells the browser not to store the page.

## 4. How timesheet privacy is enforced

1. `activities.py` and `progress.py` import no timesheet model.
2. The page receives only the values of `progress_figures`.
3. The test `test_page_reads_no_timesheet_table` records every query of the page and refuses any timesheet table name.
4. The test `test_draft_changes_do_not_change_the_page` adds and confirms draft hours, then checks that the page is identical.

## 5. Safe output

Commit messages, meeting titles and test names come from outside the portal. Django templates escape them, so a message such as `<script>` is shown as text. The test `test_source_text_is_escaped` checks this. Error messages never show file paths, stack traces or record details.
