# Test evidence

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Nusaiba, QA · v2.6 · 19 December 2026

> **Evidence of the developer's automated and browser checks.** It contains no manual QA result. QA adds its own evidence.

## 1. Where the evidence is

| File in docs/PB12/Evidence | Shows |
| --- | --- |
| `automated-tests.txt` | Final checks and 476 tests, followed by previous runs |
| `review-corrections.txt` | Review of `fcc0d4e`: the new tests before and after, 52 deliberate faults, the browser check, the commands of R04 and R05 on a copy, and the sample loader on the real database |
| `decisions-check.txt` | N03 and the PB11 correction: the new tests before and after, and the complete suite with 462 tests |
| `review-tests-before-fix.txt` | The tests of the independent review fail on the old code |
| `database-copy-check.txt` | Final migration through 0014, record comparisons, rollback and earlier evidence |
| `pb11-name-matching.txt` | What happened in PB11 when a project name was used again, before the correction |
| `browser-checks.txt` | Project date and status checks, draft access, duplicate loads and earlier Chrome and Edge results |
| `sample-data-comparison.txt` | Portal and separate calculation are equal |
| `fault-check.txt` | First set of 42 deliberate faults, all noticed. In the second set 45 of 52 were noticed, see `review-corrections.txt` |
| `overlapping-runs.txt` | Four processes at the same moment |
| `screenshots` | 18 original screenshots |

The screenshots in sections 12 and 13 show the current version. The historical screenshots in sections 2 to 11 come from a separate test portal with fictional people and the project PR500 Payments. They were not edited. All were taken again after the corrections of the independent review.

## 2. The project page has one new button

Browser check B01.

![Project page with the View progress button](../Evidence/screenshots/01-project-page-1366.png)

## 3. Before the first collection

Browser checks B03 to B05. Completion comes from tasks only. Nothing else is invented.

![Progress page before the first collection](../Evidence/screenshots/02-before-collection-1366.png)

## 4. After the scheduled command

Browser checks B06 to B08, B12 and B13. 60%, 5 commits, 4 worklogs with 11.50 h, 2 meetings, 2 test runs and 92% pass rate, as in the development brief.

![Progress page after the scheduled collection](../Evidence/screenshots/03-progress-1366.png)

## 5. Collecting again adds nothing

Browser checks B09 to B11.

![Message that no new activity was found](../Evidence/screenshots/04-repeat-collection-1366.png)

## 6. Small screens

Browser checks B14 and B30. On a small screen the tables become a list, so these pictures are very long. Open the original files to read them.

| Width | Original screenshot |
| ---: | --- |
| 320 px | [05-progress-320.png](../Evidence/screenshots/05-progress-320.png) |
| 375 px | [05-progress-375.png](../Evidence/screenshots/05-progress-375.png) |
| 390 px | [05-progress-390.png](../Evidence/screenshots/05-progress-390.png) |
| 768 px | [05-progress-768.png](../Evidence/screenshots/05-progress-768.png) |
| 1024 px | [05-progress-1024.png](../Evidence/screenshots/05-progress-1024.png) |
| 1366 px | [05-progress-1366.png](../Evidence/screenshots/05-progress-1366.png) |
| 320 px, failed collection | [09-failed-320.png](../Evidence/screenshots/09-failed-320.png) |

## 7. A project without tasks

Browser check B17.

![Empty states](../Evidence/screenshots/06-no-tasks-1366.png)

## 8. Another manager is refused

Browser checks B18 and B19. The page is the same for an unknown project.

![Access denied](../Evidence/screenshots/07-other-manager-1366.png)

## 9. The submitted week reaches the manager

Browser check B28. Before submission the same address was refused (B26).

![Submitted week](../Evidence/screenshots/08-submitted-week-1366.png)

## 10. A failed collection

Browser checks B29 and B30. The earlier figures stay.

![Failed collection](../Evidence/screenshots/09-failed-1366.png)

## 11. A completed project

Browser check B31. The history is readable and the button is gone.

![Completed project](../Evidence/screenshots/10-completed-1366.png)

## 12. Delayed in the project list

Check after correction R07, in a test portal with changed end dates. Projects that ended the day before show Delayed beside the saved status. A completed project and a project that ends today do not.

![Project list with the Delayed label](../Evidence/screenshots/11-project-list-delayed-1366.png)

## 13. A project without tasks, current version

Check after correction R08. Activity has been collected, and the page says where tasks come from.

![Link to the tasks](../Evidence/screenshots/12-no-tasks-link-1366.png)
