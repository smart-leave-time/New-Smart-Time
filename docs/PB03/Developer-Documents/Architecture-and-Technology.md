# Architecture and technology

One Django application serves HTML and handles form submissions. The project uses the existing Python 3.14.6 virtual environment, Django 6.0.11 and SQLite 3.50.4. CSS handles layout. Native browser JavaScript improves duplicate-click behaviour. No new application dependencies were added.

```text
Browser  -> config/urls.py -> portal/urls.py -> portal/views.py
                                               |    |       |
                                      permissions  forms   entries
                                               |    |       |
                                               Django models
                                                     |
                                              SQLite + triggers
Browser  <- HTML templates <- week_page <- week_summary + saved total
```

| Boundary | Responsibility |
| --- | --- |
| Session | Django authentication middleware supplies request.user. The portal checks active account, role and record ownership. |
| Read | GET selects a week, checks visibility and prepares forms. PB-02 Load Week is its own POST. Only that path runs source generation. |
| Write | POST routes use CSRF protection. The transaction reads current rows, checks the recorded balance, validates a command, writes and recalculates. |
| Result | A successful redirect shows a fresh GET. Field errors render the bound form in the same week. |
| Storage | The single SQLite file uses foreign keys, unique and check constraints, and 22 database triggers on this build. |

The local timezone used for weeks is Asia/Colombo. UTC remains the Django setting. Programmatic browser checks used external developer tooling only. Django development settings are intended for a local demo.
