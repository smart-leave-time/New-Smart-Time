# PythonAnywhere QA environment

An online copy of the portal for QA (Nusaiba) and the BA to test in a browser. It is separate from every local database and holds sample data only.

> **State of this guide (20 December 2026).** The settings and the commands were tested on a Windows computer with the online switches turned on. **Nothing has been tried on PythonAnywhere itself.** Menu names on the PythonAnywhere site can differ from the text below. The first deployment is therefore a rehearsal: write down every step that differs and correct this guide afterwards.
>
> Deploying this copy is not a QA result, not BA approval and not a release. Every QA check stays **Not executed** until a person has done it.

## 1. What this copy is, and what it must never be

| Rule | Why |
| --- | --- |
| Sample data only. Run `load_demo_data` and `load_pb02_data`. Never upload a database from a laptop | The local databases hold password hashes and the team's own test data |
| One database, owned by this copy. It is never copied back | A QA copy must not change what the developers keep |
| Its own secret key, never the one in `config/settings.py` | The development key is public in the repository history |
| The address is public. Anyone who knows it can see the sign-in page | Only passwords protect the sample data. Use long passwords and share them privately |
| No administrator account unless it is needed | `/admin/` exists, but without a superuser nobody can sign in there |

## 2. Before you start

1. Merge, in this order, with the approval of the team: the pull request that adds `backups/` to `.gitignore`, the pull request with the QA checklists (PB01, PB02, PB11) and the pull request that contains this guide and the online settings. The online switches in `config/settings.py` exist only after the last one is merged.
2. Choose the commit to test. It must be on `main`. Write its short ID in each QA sign-off form under "Commit tested". `feature/pb07-leave-data` (draft pull request 16) is **not** part of this copy.
3. Create the account at [pythonanywhere.com](https://www.pythonanywhere.com/). Ask the team whether a free account is enough. Check on the site how long a free web app runs before it must be extended, and whether outgoing connections are limited. This portal needs no outgoing connection.
4. Django 6.0 needs Python 3.12 or newer. Choose the newest version the site offers. The developer tested Python 3.14.6 and SQLite 3.50.4.

## 3. Get the code (Bash console on PythonAnywhere)

The repository is public on 25 December 2026, so `git clone https://github.com/smart-leave-time/New-Smart-Time.git` works without a key. If it becomes private, give the copy a read-only key instead of your own password:

```bash
ssh-keygen -t ed25519 -C "pythonanywhere-qa" -f ~/.ssh/qa_deploy -N ""
cat ~/.ssh/qa_deploy.pub
```

On GitHub open the repository, Settings, Deploy keys, Add deploy key. Paste the public key and leave "Allow write access" **off**. Then:

```bash
GIT_SSH_COMMAND="ssh -i ~/.ssh/qa_deploy -o IdentitiesOnly=yes" git clone git@github.com:smart-leave-time/New-Smart-Time.git
cd New-Smart-Time
git config core.sshCommand "ssh -i ~/.ssh/qa_deploy -o IdentitiesOnly=yes"
git switch main
git rev-parse --short HEAD
```

Compare the last line with the commit you chose. Never use `git add .` in this folder.

## 4. Python environment

Replace `3.12` with the version you chose.

```bash
mkvirtualenv qa-venv --python=python3.12
pip install -r requirements.txt
python -c "import sqlite3; print(sqlite3.sqlite_version)"
```

The last command prints the SQLite version. Migration 0017 uses the SQLite JSON functions, which need version **3.38 or newer**, or an older build that includes them. If the migration fails with "no such function: json_object", stop and tell the developer. Do not edit migrations.

## 5. Settings that stay outside Git

**Generate a new secret key for this copy.** Never reuse the key from `config/settings.py`, a key from your laptop or a key from another online copy. The portal refuses to start online with the development key or with no key. If the key is ever shown or sent to someone who should not have it, generate another, put it in both files below and press Reload. Everybody is then signed out.

Create `~/qa-env.sh` in your home folder, **not** in the project folder:

```bash
python -c "import secrets; print(secrets.token_urlsafe(60))"
nano ~/qa-env.sh
chmod 600 ~/qa-env.sh
```

Put these lines in the file. Use the value printed by the first command and your own user name:

```bash
export DJANGO_DEBUG=0
export DJANGO_SECRET_KEY='the-long-value-printed-above'
export DJANGO_ALLOWED_HOSTS='YOURUSER.pythonanywhere.com'
export DJANGO_CSRF_TRUSTED_ORIGINS='https://YOURUSER.pythonanywhere.com'
```

To let users reset a forgotten password, add a mail server to this file and to the WSGI file in section 7. Without it the reset page asks the user to contact the administrator. Check on the site which mail servers your account may reach.

```bash
export DJANGO_EMAIL_HOST='smtp.example.com'
export DJANGO_EMAIL_PORT=587
export DJANGO_EMAIL_USER='the-mail-account'
export DJANGO_EMAIL_PASSWORD='the-mail-password'
export DJANGO_EMAIL_FROM='the-sender-address'
```

Each account also needs an email address, which an administrator enters in the admin pages.

Load it in every console session with `source ~/qa-env.sh`. With `DJANGO_DEBUG=0` the portal refuses to start without its own secret key, and it turns on secure cookies. Without any variable the settings are the local development settings, exactly as before.

**The redirect from `http://` to `https://` is done by PythonAnywhere** (the Force HTTPS switch in section 7), not by the portal. Do not add `DJANGO_SSL_REDIRECT=1` unless you have a reason. It makes Django redirect too, and it trusts the `X-Forwarded-Proto` header of the host. This guide could not confirm in PythonAnywhere's own documentation that the host sends that header. If it does not, every request looks like plain HTTP to Django and the browser reports "too many redirects". Without the variable that loop cannot happen. Sign-in still works over HTTPS, because the secure cookies and `DJANGO_CSRF_TRUSTED_ORIGINS` do not depend on the header.

## 6. Create the empty database with sample data

```bash
cd ~/New-Smart-Time
source ~/qa-env.sh
python manage.py check
python manage.py migrate --plan
python manage.py migrate
python manage.py load_demo_data
python manage.py load_pb02_data
python manage.py check_records
python manage.py collectstatic --noinput
python manage.py migrate --check; echo "migrate exit: $?"
```

Expected: `check` finds no issues, `migrate` applies 0001 to 0020, the loaders create 9, 16, 12, 11 and 21 records, `check_records` reports "No differences found" and `migrate --check` exits with 0. The sample users have **no password**. Set one for each account the testers need:

```bash
python manage.py changepassword E01
python manage.py changepassword E02
python manage.py changepassword E03
python manage.py changepassword M01
python manage.py changepassword M02
```

## 7. Create the web app (Web tab)

1. Add a new web app, choose **Manual configuration** (not the Django wizard) and the same Python version as in section 4.
2. **Source code** and **Working directory**: `/home/YOURUSER/New-Smart-Time`
3. **Virtualenv**: `/home/YOURUSER/.virtualenvs/qa-venv`
4. **Static files**: URL `/static/`, directory `/home/YOURUSER/New-Smart-Time/staticfiles`
5. Turn **Force HTTPS** on.
6. Open the WSGI configuration file from the Web tab. Replace everything in it with the following, using your user name and the same values as in `~/qa-env.sh`:

```python
import os
import sys

path = '/home/YOURUSER/New-Smart-Time'
if path not in sys.path:
    sys.path.insert(0, path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
os.environ['DJANGO_DEBUG'] = '0'
os.environ['DJANGO_SECRET_KEY'] = 'the-long-value-printed-above'
os.environ['DJANGO_ALLOWED_HOSTS'] = 'YOURUSER.pythonanywhere.com'
os.environ['DJANGO_CSRF_TRUSTED_ORIGINS'] = 'https://YOURUSER.pythonanywhere.com'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

7. Press **Reload**. Open `https://YOURUSER.pythonanywhere.com/`.

The secret key is now in two files in your home folder. Neither is in Git.

## 8. Check the copy before QA starts

Run in the console, with `source ~/qa-env.sh` first:

```bash
python manage.py check --deploy
```

Two warnings are expected. `security.W004` (no HSTS) is left out on purpose for a test copy on a shared domain. `security.W008` (redirect not set) is expected because PythonAnywhere does the redirect. Any other warning must be looked at.

In the browser:

| Check | Expected |
| --- | --- |
| Open the address with `http://` | PythonAnywhere changes it to `https://`. If it does not, turn Force HTTPS on and press Reload |
| The page has its colours and layout | The static files are found. If not, check the Static files row and run `collectstatic` again |
| Sign in as E01, then M01, with the passwords you set | Each role sees its own dashboard |
| Open `/employee/my-timesheet/` as M01 | 403 "Access denied." |
| Open `/admin/` | The admin sign-in page. Nobody can sign in without an administrator |
| A wrong URL, for example `/nothing/` | A plain error page without a code listing. Debug mode is off |

If the browser says "too many redirects", `DJANGO_SSL_REDIRECT=1` is set in `~/qa-env.sh` or in the WSGI file. Remove it from both and press Reload.

If a page shows a long error with settings, `DJANGO_DEBUG` is not 0. Turn the site off in the Web tab and fix the WSGI file.

## 9. Hand over to QA

- Give QA the address, the commit ID and the passwords by a private channel.
- QA follows the test sheets in each feature's `Test-Cases` folder: [PB01](../PB01/Test-Cases/), [PB02](../PB02/Test-Cases/), [PB03](../PB03/Test-Cases/), [PB04](../PB04/Test-Cases/), [PB05](../PB05/Test-Cases/), [PB11](../PB11/Test-Cases/) and [PB12](../PB12/Test-Cases/). The sign-off forms are in `04-Testing`.
- Testers fill in their own results and the sign-off forms. The results already in the test sheets come from an automated browser run and are not a QA result. A deployment does not change that.
- Sample dates are in December 2026. The checks that depend on "this week" or "yesterday" need the real date of the test day.
- To start a test again from clean data, follow section 10 and make a new database.

## 10. Update to a newer commit, restore or reset

Always back up first. Keep the backups outside the project folder, because they hold password hashes:

```bash
cd ~/New-Smart-Time
source ~/qa-env.sh
mkdir -p ~/qa-backups
cp db.sqlite3 ~/qa-backups/db-$(date +%Y%m%d-%H%M%S).sqlite3
git fetch origin
git switch main
git merge --ff-only origin/main
pip install -r requirements.txt
python manage.py migrate --plan
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check_records
```

Press Reload on the Web tab and write the new commit ID in the sign-off forms. Results recorded on an older commit belong to that commit.

- **Restore:** turn the site off, copy a backup over `db.sqlite3`, switch to the older commit with `git switch --detach <commit>`, press Reload.
- **Start again with clean sample data:** turn the site off, move `db.sqlite3` into `~/qa-backups`, run the commands of section 6 again, press Reload. Passwords must be set again.

## 11. What this guide does not cover

- A real domain, a paid plan or a password for the whole site.
- A scheduled task that collects project activity every 15 minutes. It is not registered, and the BA has not decided it.
- Real employee data. The portal is not ready for it.
- Leave data (PB07). It is not part of `main`.
