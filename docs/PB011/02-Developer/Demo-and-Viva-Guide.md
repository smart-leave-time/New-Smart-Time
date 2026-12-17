# Demo and viva guide

**Smart Time and Leave Assistance** · PB011 · Project setup, work environments and assignment

Review owner — Developer / Sanjay · v1.0 · 17 December 2026 · AI draft pending role review

> A manager needs to know where people are assigned and how much work they have planned. The portal puts the project, tools, team and tasks together. Employees receive a smaller personal view.

## Prepare an isolated demonstration

Use a disposable checkout of main at 1fe2e22 without db.sqlite3. Create a Python 3.14 virtual environment, activate it and run python -m pip install -r requirements.txt. Confirm config/settings.py points to the new checkout. Run these commands only there.

~~~powershell
python manage.py migrate
python manage.py load_demo_data
python manage.py load_pb02_data
python manage.py changepassword M01
python manage.py changepassword E01
python manage.py runserver
~~~

Use http://127.0.0.1:8000/ and repeat changepassword privately for M02, E02 and E03 if needed. New accounts start without usable passwords. Never capture credentials. Recreate the sandbox to reset it. Repeating the loader preserves edits.

M01 Anu Silva manages E01 Ravi Perera and E02 Maya Fernando. M02 Isha Dias manages E03 Dev Costa. Use private test credentials only.

## Suggested demonstration

1. Sign in as M01. Open Projects. Expect PR001, PR002 and PR004. Show that PR003 belongs to M02.

2. Create Website beginning 14 December 2026. Expect PR005 on a clean database. Try PORTAL as another name and show the inline duplicate message.

3. Open Portal and show the three links. Load Jira tasks twice. Expect seven then zero. JT01 groups two dates. JT05 has no work and remains To do.

4. Assign E02 as Tester for 8.00 h. Show the badge and scroll up to the warning. Explain why 32.00 exceeds 28.00 and why the save succeeded.

5. Switch to E01. Show PR001 and PR004 and only personal tasks. Try /manager/projects/ for plain 403. Switch to M02 and request PR001 to demonstrate the project denial page.

6. On a disposable database only, complete PR004 as M01. Confirm that forms disappear and links remain. Point out the misleading empty message. Never complete the shared sample record.

## Viva practice   /   01–08

### 01   What problem does this solve?

It gives managers a project plan and helps employees find their tools, tasks and planned time.

### 02   How does the request reach Django?

The root URL configuration includes portal routes. A named path selects the view and passes captured values.

### 03   What is MVT?

A model stores and validates data, a view handles HTTP and a template renders the response.

### 04   Why two project identifiers?

The numeric primary key connects tables. PR001 is a readable public code.

### 05   Who sets the manager?

project_create supplies the signed-in manager. The project form excludes the owner.

### 06   How is a new ID allocated?

Read matching PR suffixes, add one to the maximum and pad to at least three digits.

### 07   Why a separate assignment model?

The project-to-employee link also carries role, weekly hours, activation and a timestamp.

### 08   Why use Decimal?

Hours have a two-decimal scale. Decimal avoids binary floating-point surprises when comparing totals.

## Viva practice   /   09–16

### 09   How is load defined?

Sum active assignment hours on all projects except Completed, including Planned and On hold.

### 10   What if the total equals the schedule?

No overload. The code uses greater than. E02 reaches 28.00 after 4.00 additional hours.

### 11   Why warn without blocking?

An authorised manager may intentionally plan extra work. The overload must remain apparent.

### 12   Is a missing schedule zero?

No. An empty query produces None. A schedule of zero-hour rows sums to zero.

### 13   How are duplicate imports avoided?

Group by task ID and skip existing project keys. A unique constraint also protects the pair.

### 14   What determines Jira status?

Any activity or positive worklog yields In progress. Otherwise use To do.

### 15   Where does the Jira title come from?

The last activity ordered by date then primary key supplies it.

### 16   Can a Jira task be unassigned?

Yes. A latest activity employee outside the assignment set leaves the assignee null.

## Viva practice   /   17–24

### 17   Why does a manager get a 403 for a missing ID?

It gives the same response as a project belonging to another manager.

### 18   How do forms share a screen?

Each section has a different URL and prefix. Invalid submissions reopen only the bound form.

### 19   Why redirect after saving?

A refresh repeats the detail GET instead of repeating the posted change.

### 20   What is a CSRF token?

A per-request form value checked by Django middleware to protect unsafe requests in a user session.

### 21   Why use three layers for a completed project?

The UI removes controls, the model rejects saves and SQLite guards covered inserts and updates.

### 22   Why does a green test suite miss the warning bug?

A response can contain the message even when the browser scroll position hides it.

### 23   How do you prove the merge?

The feature commit is the second parent of main at 1fe2e22. Approval is a separate question.

### 24   What should improve next?

Unify case handling, make warning placement reliable, correct completed hints and confirm membership policy.

## Explain the limitations honestly

The demonstration reads local samples. It does not collect external activity live or calculate actual effort. Accented name variants both saved in the observed run. The team still needs to settle whether inactive assignees are eligible and whether task editing is required.
