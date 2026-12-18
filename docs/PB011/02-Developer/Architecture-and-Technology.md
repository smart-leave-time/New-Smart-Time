# Architecture and technology

**Smart Time and Leave Assistance** · PB011 · Project setup, work environments and assignment

Review owner — Developer / Sanjay · v1.0 · 17 December 2026 · AI draft pending role review

> MVT means Model, View and Template. The model holds data rules, the view decides what the request can do, and the template turns permitted data into HTML.

## System architecture

~~~text
Manager or employee browser
    | GET a page or POST a form with a CSRF token
    v
config/urls.py  ->  portal/urls.py  ->  portal/views.py
                                           |    |
                   forms and permissions <-+    +-> projects.py
                                           |           |
                                           v           v
                                       models.py  -> SQLite
                                           |
                         view builds a permitted context
                                           v
          HTML + CSS  <-  portal/templates/portal/*.html
               |
               +----> browser (or redirect followed by a GET)
~~~

## Why this stack fits the coursework

| Technology | Practical reason and responsibility |
| --- | --- |
| Python and Django | Python 3.14.6 and Django 6.0.11 reuse sessions, forms, ORM queries, CSRF checks and the built-in test runner. |
| HTML, Django Templates and CSS | Server-rendered pages share a workspace. Native details elements expand three forms without a new JavaScript dependency. |
| SQLite 3.50.4 | One local file supports relationships, constraints and triggers for a classroom demo. Concurrent writes still need testing. |
| Git and GitHub | A feature branch and merge commit identify the exact revision under review. |

## From request to response

1. Django resolves /manager/projects/PR001/team/ to project_add with section member. Session and authentication middleware attach the current account. CSRF middleware checks unsafe requests.

2. The role wrapper and managed_project check the caller and project ownership. A completed record redirects with a message. AssignmentForm restricts choices to direct reports and parses the hours as Decimal.

3. Invalid data re-renders project_detail.html with a bound form. Valid data enters a transaction. save_assignment looks up the pair and inserts or updates it. ValidatedRecord calls full_clean before the database write.

4. After saving, capacity_status sums eligible rows and the schedule. The view queues success and any warning. A redirect to the detail URL with #team triggers a GET. The browser scrolls to Team.

5. An employee GET follows a separate route. Filtered prefetched lists supply each card’s membership, links and personal tasks. No project save updates a timesheet.

## Folder map and dependencies

| Path | Responsibility |
| --- | --- |
| config/ | Settings, URL root and WSGI or ASGI entry points. |
| portal/ | Views, validation, queries, business rules and models. |
| portal/migrations/ | 0006 depends on 0005 and reuses the 0004 trigger helper. |
| portal/management/commands/ | Load accounts, projects, schedules and sample activity. |
| portal/templates/portal/ | Project screens, navigation, messages and denial page. |
| portal/static/portal/ | Shared responsive styles and existing scripts. |
| portal/test_pb11_*.py | Model, access and view checks. |

> PB-01 supplies roles. PB-02 supplies inputs. PB-03 recorded hours remain independent. Environment URLs are links. No live API call occurs in the loader.
