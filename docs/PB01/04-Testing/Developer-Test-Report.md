# Developer verification / PB-01

**12 December 2026 / Independent QA pending**

Branch `feature/pb01-centralized-system`. Local source revision `7a9aa76baf3c43bbce658ea6cbba971738635fff`. Windows, Python 3.14.6, Django 6.0.11, SQLite 3.50.4. The [architecture](../03-Development/Architecture-and-Technology.md) lists the remaining dependencies.

## Observed results

| Run | Discovered | Passed | Failures | Errors | Skipped | Django test time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Temporary local clone of committed HEAD | 57 | 57 | 0 | 0 | 0 | 8.991 s |
| Working checkout during documentation edits | 57 | 57 | 0 | 0 | 0 | 10.929 s |

The previous baseline was 57 passes. The change in test count and passes is zero. The supplied earlier transcript reported 10.243 seconds without an exact revision. Times above are measured by the Django test runner and exclude installation and setup. They are not performance benchmarks or code coverage measurements.

| Module | Passed in clean run | Example behaviours |
| --- | ---: | --- |
| portal.tests | 18 | Model constraints, sample conflicts, administration |
| portal.test_auth | 11 | Invalid inputs, roles, sessions and CSRF |
| portal.test_access | 15 | Ownership, reassignment, draft privacy and detail denial |
| portal.test_dashboard | 9 | Totals, unique people, badges and empty states |
| portal.test_acceptance | 4 | Admin creation, shared error, saved links and all 20 access combinations |

## Method and boundaries

1. At intake the tracked tree matched HEAD. There were eleven untracked Stage 07 files and a separate zero-byte file named `git`. Neither set was part of the local clone. The current documentation changes have no published build ID.
2. A temporary clone of the local repository used a fresh virtual environment, a successful install from requirements.txt and a new SQLite file. System checks, migrations and `migrate --check` succeeded. Two `load_demo_data` runs reported 9 and then 0. The suite ran with verbosity 2 in Django's temporary in-memory database and completed with OK.
3. In the working checkout, `pip check` found no broken requirements. System checks reported no issues. `makemigrations --check --dry-run` detected no changes. A read-only development snapshot copied into memory had zero pending migrations. For the working test run both normal and test connections used memory under the single default alias.
4. The live GitHub feature branch pointed to `2dfc1e8df3e17cf06a8e73220723cb207e9d4671`. The local clone tested the newer local commit. No fresh GitHub installation of the final documentation revision has been verified.

## Repeat in a clean QA checkout

Follow the [README](../../../README.md) through environment setup and migration. With the virtual environment active, record the output from the following commands.

```powershell
git rev-parse HEAD
git status --short --branch
python -m pip check
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py load_demo_data
python manage.py load_demo_data
python manage.py test --verbosity 2
```

## Evidence still needed

No manual browser test was performed during Stage 07. The earlier Stage 06A guide describes developer browser checks. Those runs cannot certify the final published build. The [manual worksheet](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB01/04-Testing/QA-Checks.csv) remains open for independent setup, separate browser profiles, session history, restart, keyboard access, display widths and the other acceptance observations. Record the actual commit, browser version, tester, date and evidence. Keep any original defect and retest records.

## Sprint 1 fix, added December 2026 (23 December 2026)

Branch `fix/sign-in-lockout`, built from `origin/main` at `9b1da6f`. The earlier sections above are dated evidence of Sprint 1 and were not changed.

| Run | Discovered | Passed | Failures | Errors | Time |
| --- | ---: | ---: | ---: | ---: | ---: |
| `origin/main` before the change | 581 | 581 | 0 | 0 | 115 s |
| New tests only, before the fix | 26 | 8 | 16 | 2 | 37 s |
| Full suite after the fix | 607 | 607 | 0 | 0 | 148 s |

The 8 new tests that passed before the fix guard behaviour that must not change, for example blank fields, the staff check at `/admin/login/` and the password check running outside a transaction. `portal/test_sign_in_lockout.py` holds all 26. Existing tests were not edited.
