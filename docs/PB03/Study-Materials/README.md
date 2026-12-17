# PB-03 · What counts as recorded time?

**[Read the two-page revision guide](00-Start-Here.pdf)**

Explain how a suggestion becomes recorded work. Follow one correction, one rejection and a manual save. Then check that a retry leaves the same total.

Check the draft → Validate input → Save decision → Recalculate

## Reading order

Start with one row per study session. Close the guide and try the task from memory. Use the repository README for current setup instructions. Older stage guides describe the code and test results at that point in the project.

| Stage | PDF and searchable text | What to practise |
| --- | --- | --- |
| 07 | [Final Study Guide](Stage-07-Final-Study-Guide.pdf) · [Markdown](Markdown/Stage-07-Final-Study-Guide.md) | Start on pp. 3–9 for the finished workflow. Use pp. 13–15 to rehearse the demo. |
| 03 | [Suggestion Decisions Guide](Stage-03-Suggestion-Decisions-Guide.pdf) · [Markdown](Markdown/Stage-03-Suggestion-Decisions-Guide.md) | Trace confirm, edit and reject. Locate the original and final fields. |
| 04 | [Manual Entries Guide](Stage-04-Manual-Entries-Guide.pdf) · [Markdown](Markdown/Stage-04-Manual-Entries-Guide.md) | Follow one manual save. Repeat the request on paper using the same ID. |
| 02 | [Database Guide](Stage-02-Database-Guide.pdf) · [Markdown](Markdown/Stage-02-Database-Guide.md) | Use pp. 8–14 as a database reference. Find the links back to Timesheet. |
| 05 | [Frontend Integration Guide](Stage-05-Frontend-Integration-Guide.pdf) · [Markdown](Markdown/Stage-05-Frontend-Integration-Guide.md) | Follow the form from a button to the server and back to the page. |
| 06 | [Testing Guide](Stage-06-Testing-Guide.pdf) · [Markdown](Markdown/Stage-06-Testing-Guide.md) | Study a duplicate save, a rejected request and a failed update. |
| 01 | [Preparation Guide](Stage-01-Preparation-Guide.pdf) · [Markdown](Markdown/Stage-01-Preparation-Guide.md) | Read the early plan last. Separate proposals from the finished code. |

## How does the same employee get 4.25 hours for a week and 12.25 on the dashboard?

Use a fresh E01 draft for 7–13 December 2026 with zero opening hours. Start with the PB-02 suggestions. Cover the last column and predict the running weekly total.

| Action | Change in this draft | Week so far |
| --- | --- | --- |
| Confirm | Accept MT01 for 0.50 on Monday. | 0.50 h |
| Edit | Monday JT01 goes from 3.00 to 2.50. Confirm. | 3.00 h |
| Reject | Keep JT02 for reference. It contributes zero. | 3.00 h |
| Add work | Save Tuesday’s 1.25 for Portal once. | 4.25 h |

**Week = 0 + 0.50 + 2.50 + 1.25 = 4.25 h     /     Dashboard = 12.25 h**

The dashboard also includes 8.00 hours from TS01 and TS04. Friday’s JT01 remains unconfirmed. For the demo, change Monday’s project from Portal to Internal and choose Save and confirm. Opening Edit alone saves nothing.

**What is left of the 16.00 suggested hours at the PB-02 test cutoff?**

Remove the original MT01 and Monday JT01 amounts from the pending suggestions. JT02 was blank. That leaves 16.00 − 0.50 − 3.00 = 12.50 h suggested alongside 4.25 h recorded.

## Code walkthrough

| Project file | Search for | How it works |
| --- | --- | --- |
| `portal/views.py` | record_work | The employee sends a POST request to save work. Django checks the session and form token. The save service checks that this person can edit the draft. |
| `portal/forms.py` | EntryForm and ManualEntryForm | The forms require positive hours with up to two decimal places. The project list comes from the employee’s own Calendar and Jira data. Manual dates must fit the week. |
| `portal/entries.py` | decide | A reviewed or changed suggestion cannot be saved from an old form. Confirmation stores final hours and project separately. Rejection retains the source details. |
| `portal/entries.py` | add_manual | A UUID is a unique save ID. Sending the same ID and values twice on one sheet has one effect. Reusing that ID for changed values produces an error. |
| `portal/entries.py` | save_entry and recorded_hours | Add opening hours, confirmed final hours and manual hours separately. A transaction saves the rows and total together. If a write fails, the database rolls back the changes. |

## Viva practice

Cover each answer and explain it in your own words.

1. **What if TS04 already has 2.00 hours and I add 1.25?** Its opening hours preserve the earlier work. The weekly total becomes 3.25 even when the earlier hours have no daily breakdown.
2. **Can I confirm a blank duration directly?** No. Edit the row, enter the hours and explicitly confirm it, or reject it. A reviewed decision cannot be reopened in this version.
3. **Why not sum every suggestion?** Unconfirmed and rejected rows contribute zero. A confirmed correction uses its final hours, so the original 3.00 is never added a second time.
4. **Can a manager edit Ravi’s draft?** No. The manager can see only pending sheets from direct reports. The save operation requires the employee’s own draft.

## Try a focused test

Open the project folder that contains `manage.py` and activate its virtual environment. The study ZIP contains documents. Run the command in the Django project. Django creates a separate test database.

```powershell
python manage.py test portal.test_pb03_manual.ManualTests.test_worked_example_and_dashboard
```

The test keeps Portal for JT01 and checks the same arithmetic. The demo also changes the project to Internal. Neither project name changes the sum.

## Reference shelf

Use the first two resources for your first revision session. The other files are available when you need more detail.

- [Demo and viva](../Developer-Documents/Demo-and-Viva-Guide.md)
- [Hour calculation](../Developer-Documents/Recorded-Hours-Calculation.md)
- [Sample workbook](../QA-Handover/Sample-Data.xlsx)
- [Expected results](../QA-Handover/Expected-Results.xlsx)
- [Acceptance criteria](../QA-Handover/Acceptance-Criteria.md)
- [Technical overview](../Developer-Documents/Technical-Overview.md)
- [Architecture](../Developer-Documents/Architecture-and-Technology.md)
- [Code map](../Developer-Documents/Implementation-Notes.md)
- [Business logic](../Developer-Documents/Business-Logic.md)
- [Access and validation](../Developer-Documents/Validation-and-Access-Rules.md)
- [Database design](../Developer-Documents/Database-Design.md)
- [Data dictionary](../Developer-Documents/Data-Dictionary.md)
- [Developer checks](../Developer-Documents/Developer-Test-Report.md)
- [Known limitations](../Developer-Documents/Known-Limitations.md)

---

Try explaining all three backlogs using just E01 and JT01.
