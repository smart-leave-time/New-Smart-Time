# PB-01 architecture and technology

The browser receives server-rendered HTML. Django decides which records may appear before the template renders. The same filtered records drive the table, totals and permitted detail links.

```mermaid
flowchart LR
  B[Browser] --> R[config.urls and portal.urls]
  R --> V[Views and forms]
  V --> P[Profile and visibility checks]
  P --> O[Django ORM]
  V --> O
  O <--> DB[(SQLite)]
  V --> T[Django templates]
  T --> B
  R --> A[Django admin]
  A --> O
```

## Verified local environment

| Component | Installed version or implementation | Purpose and trade-off |
| --- | --- | --- |
| Python | 3.14.6 on Windows | Runs the project and management commands. Use the project environment to avoid package conflicts. |
| Django | 6.0.11 | Provides users, ORM, sessions, templates, administration and tests. Views must still enforce record permissions. |
| SQLite | 3.50.4 via Python | One local database per installation. The second portal migration uses SQLite-specific triggers. |
| Other Python dependencies | asgiref 3.13.0, sqlparse 0.6.1, tzdata 2026.6 | Async support, SQL parsing and time zone data. All four pins matched requirements.txt. |
| Frontend | HTML, CSS Grid and Flexbox, vanilla JavaScript | Responsive layout, status labels, password toggle and page history handling. No separate JavaScript package installation. |
| Git and GitHub | Git 2.56.1.windows.2 | A commit identifies a reproducible revision. The local branch can be ahead of GitHub. |

## Settings checked in config/settings.py

- `BASE_DIR` points to the project root. `DATABASES` contains only `default`, using `django.db.backends.sqlite3` and `BASE_DIR / 'db.sqlite3'`. A shared demo means two browsers on one server and database.
- This is a local configuration. `DEBUG=True`, `ALLOWED_HOSTS=[]`. The development signing setting is defined directly in the source. The application does not read a local key file. No value is reproduced here.
- `portal.apps.PortalConfig` joins Django admin, auth, content types, sessions, messages and static files. Middleware covers security, sessions, common request handling, CSRF, authentication, messages and clickjacking protection.
- `ROOT_URLCONF` is `config.urls`. DjangoTemplates uses `APP_DIRS=True`, no extra template directories and request, auth and message context processors. `STATIC_URL` is `static/`.
- `LANGUAGE_CODE` is `en-us`, `TIME_ZONE` is `UTC` and internationalization and timezone support are enabled. Password validators cover similarity, minimum length, common values and numeric-only values.

See [implementation notes](Implementation-Notes.md) for routes and examples, and the [physical schema](Data-Dictionary.md) for the ER diagram.

## Sign-in lockout (Sprint 1 fix)

The count of wrong passwords is stored in the database table `portal_signinattempt`, not in Django's cache. The default cache lives inside one process, and a web host can run several processes, so each would count separately and an attacker would get five tries per process. The database is shared, and SQLite admits one writer at a time, which is what makes the numbering of tries safe. See the [implementation notes](Implementation-Notes.md#sign-in-lockout-sprint-1-fix).
