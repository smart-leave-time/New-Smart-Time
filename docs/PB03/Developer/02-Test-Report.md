# Developer  /  Test report and QA handover

**Template · No tests executed in this pack**

Record branch, commit, date, Python and Django versions, database and sample data setup. Run from the activated project environment.

```powershell
git status -sb
git --no-pager log -1 --oneline
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test
```

| Check | Actual result | Evidence |
|---|---|---|
| System and migration checks | Pending | |
| Full suite, including PB-01 and PB-02 | Pending | |
| PB-03 decisions and totals | Pending | |
| Permissions and retries | Pending | |
| Desktop and mobile | Pending | |

Record actual counts and failed test names. Attach relevant screenshots without passwords. List known defects and affected criteria. Give QA the pull request, exact commit, setup steps, test account IDs and approved BA examples. Share demo credentials privately.
