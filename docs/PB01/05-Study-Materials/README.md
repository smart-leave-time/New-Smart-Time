# PB-01 · Who can see a timesheet?

**[Read the two-page revision guide](00-Start-Here.pdf)**

Follow one request from sign-in to the dashboard. Explain why two people using the same database can see different rows and different totals.

Sign in → Find the role → Filter sheets → Show totals

## Reading order

Start with one row per study session. Close the guide and try the task from memory. Use the repository README for current setup instructions. Older stage guides describe the code and test results at that point in the project.

| Stage | Open the PDF | What to practise |
| --- | --- | --- |
| 02 | [Database and sample data](Stage-02-Guide.pdf) | Draw one manager, two employees and their sheets. Mark each foreign key. |
| 03 | [Sign-in and authentication](Stage-03-Complete-Guide.pdf) | Trace SignInForm and the session. A session lets Django recognise the next request. |
| 04 | [Access control and viva practice](Stage-04-Commands-and-Viva-Guide.pdf) | Explain why the server checks a saved link again, even after sign-in. |
| 05 | [Dashboards](Stage-05-Dashboard-Study-Guide.pdf) | Calculate both totals before looking at the dashboard template. |
| 06A | [Final review](Stage-06A-Final-Review-Study-Guide.pdf) | Review the access tests. Practise explaining a denied request in one minute. |

## Ravi and his manager open the dashboard. Which sheets can each person see?

Use the original PB-01 workbook. Ravi (E01) and E02 report to M01. E03 reports to M02. Cover the last column below and decide who can open each sheet.

| Sheet | Owner, status and hours | Can open it |
| --- | --- | --- |
| TS01 | E01    /    Pending review    /    6.00 h | E01 and M01 |
| TS02 | E02    /    Pending review    /    4.00 h | E02 and M01 |
| TS03 | E03    /    Pending review    /    7.00 h | E03 and M02 |
| TS04 | E01    /    Draft    /    2.00 h | E01 only |

**Ravi sees 6 + 2 = 8 h. M01 sees 6 + 4 = 10 h.**

An employee sees their own sheets. A manager sees pending sheets from direct reports. TS04 belongs to Ravi, but it is still a draft. A saved link to TS04 gives M01 an HTTP 403 response.

**If M01 receives a direct link to TS03, does Pending review give access?**

No. E03 reports to M02. Compare TS03 with TS04 to see the two checks separately. TS03 fails the team check. TS04 fails the status check.

## Code walkthrough

| Project file | Search for | How it works |
| --- | --- | --- |
| `portal/models.py` | EmployeeProfile → Timesheet | A foreign key stores a link between rows. Each sheet belongs to one employee. Each employee has one assigned manager. |
| `portal/views.py` | sign_in | The view checks the form and signs the user in. The session identifies the same user on later requests. |
| `portal/forms.py` | portal_role | It checks for an employee or manager profile. A user with both profiles or neither gets no portal role. |
| `portal/permissions.py` | visible_timesheets | This function builds a QuerySet, a database query for the allowed rows. The manager filter checks the reporting line and the sheet status. |
| `portal/views.py` | dashboard and timesheet_detail | The dashboard adds only the permitted rows. Opening a single sheet checks permission again before showing details. |

## Viva practice

Cover each answer and explain it in your own words.

1. **How do authentication and authorisation differ?** Authentication checks who you are. Authorisation decides which records you can open.
2. **Why is hiding a link in HTML insufficient?** A visitor can request the URL directly. The Django view must check access for that request.
3. **What if TS04 alone changes to Pending review?** Ravi still sees 8.00 h. M01 would see TS01, TS02 and TS04 for 12.00 h in this example.
4. **What happens after sign-out?** Django ends the session. Opening a protected link again sends the visitor to sign-in.

## Try a focused test

Open the project folder that contains `manage.py` and activate its virtual environment. The study ZIP contains documents. Run the command in the Django project. Django creates a separate test database.

```powershell
python manage.py test portal.test_access
```

Look for test_manager_cannot_open_draft. Predict the response for TS04 and check the assertion in portal/test_access.py.

## Reference shelf

Use the first two resources for your first revision session. The other files are available when you need more detail.

- [Workbook](../01-Requirements/Sample-Data.xlsx)
- [Access rules](../01-Requirements/Access-Rules.pdf)
- [Use case](../02-Design/Use-Case.pdf)
- [Activity diagram](../02-Design/Activity-Diagram.pdf)
- [Sequence diagram](../02-Design/Sequence-Diagram.pdf)
- [Requirements](../01-Requirements/Requirements.md)
- [Twenty viva questions](Viva.md)
- [Data dictionary](../03-Development/Data-Dictionary.md)
- [Architecture](../03-Development/Architecture-and-Technology.md)
- [Code map](../03-Development/Implementation-Notes.md)
- [Developer tests](../04-Testing/Developer-Test-Report.md)

---

Next, PB-02 uses the signed-in employee to find the right week.
