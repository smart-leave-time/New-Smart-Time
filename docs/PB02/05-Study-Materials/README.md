# PB-02 · Where do suggestions come from?

**[Read the two-page revision guide](00-Start-Here.pdf)**

Turn sample Calendar meetings and Jira worklogs into possible entries. Explain which hours are known, which are missing and why the saved total can still be zero.

Choose a date → Find the week → Read activities → Suggest hours

## Reading order

Start with one row per study session. Close the guide and try the task from memory. Use the repository README for current setup instructions. Older stage guides describe the code and test results at that point in the project.

| Stage | PDF and searchable text | What to practise |
| --- | --- | --- |
| 02 | [Database Guide](Stage-02-Database-Guide.pdf) · [Markdown](Markdown/Stage-02-Database-Guide.md) | Match CalendarMeeting and JiraTaskActivity to their workbook rows. |
| 03 | [Week Selection Guide](Stage-03-Week-Selection-Guide.pdf) · [Markdown](Markdown/Stage-03-Week-Selection-Guide.md) | Pick a Wednesday. Find its Monday and explain how Django reuses the sheet. |
| 04 | [Suggestion Generation Guide](Stage-04-Suggestion-Generation-Guide.pdf) · [Markdown](Markdown/Stage-04-Suggestion-Generation-Guide.md) | Read pp. 8–12 for calculations and pp. 15–26 for generation. Try pp. 58–60 for viva practice. |
| 05 | [UI Report](Stage-05-UI-Report.pdf) · [Markdown](Markdown/Stage-05-UI-Report.md) | Find one missing duration, one warning and the recorded total in the interface. |

## Why does Ravi see 16.00 suggested hours and 0.00 recorded hours?

Use a fresh E01 draft for 7–13 December 2026. The tests fix the clock at noon on Saturday 12 December in Colombo. Some rows below group two activities together.

| Source | What happened | Result |
| --- | --- | --- |
| MT01 | Monday’s completed 30-minute meeting | 0.50 estimated |
| JT01 | Two dates, Monday and Friday | 3.00 and 1.50 |
| JT02 | Active task with no logged time | Hours required |
| MT02 + MT03 | Tuesday’s two meetings overlap | Both blank |
| JT03 | Tuesday’s Jira worklog for testing navigation | 2.00 logged |
| MT04 + JT04 | Wednesday has 1.00 + 8.00 h. Capacity is 8. | 1.00 h over |

**9 suggestions   /   16.00 h known   /   3 blanks   /   0.00 h recorded**

A blank means the employee needs to decide the duration. Wednesday keeps all 9.00 hours and displays a warning. The test clock excludes MT07 and JT10. A fresh draft after the weekend can show 11 suggestions.

**Can you reconstruct the 16.00 hours without counting a blank?**

Monday gives 0.50 + 3.00. Tuesday gives 2.00. Wednesday gives 1.00 + 8.00. Friday gives 1.50. Add 3.50 + 2.00 + 9.00 + 1.50 to get 16.00 hours.

## Code walkthrough

| Project file | Search for | How it works |
| --- | --- | --- |
| `portal/forms.py` | WeekSelectionForm | The form checks that the date is valid. The view uses the Monday of that week, so two dates in one week lead to the same sheet. |
| `portal/views.py` | load_employee_week | get_or_create looks up the employee and Monday together. A missing week starts as a draft with zero recorded hours. Only a draft is refreshed. |
| `portal/suggestions.py` | source_rows | Eligible meetings must be accepted and finished. A logged task contributes its daily duration. Overlapping meetings and active tasks with no log need hours. |
| `portal/suggestions.py` | refresh_suggestions | On one sheet, source type, reference and date identify a row. Refresh may update or remove untouched suggestions. Reviewed rows keep the employee’s choices. |
| `portal/suggestions.py` | week_summary | It groups rows by date, counts blanks and adds known unconfirmed durations. This is how the interface can show a warning without changing recorded time. |

## Viva practice

Cover each answer and explain it in your own words.

1. **Why does JT01 appear twice?** The Monday and Friday logs have different dates. Removing the date from the lookup would mix those entries.
2. **If one meeting ends as another begins, do they overlap?** No. They share no time. The comparison uses a strict less-than sign at both ends.
3. **Does loading the week twice double the hours?** No. The same week and source rows are reused. The refresh leaves recorded hours alone.
4. **Why might the real page show 11 suggestions?** After the test cutoff, MT07 finishes and Sunday’s JT10 becomes eligible. Compare like dates and clocks.

## Try a focused test

Open the project folder that contains `manage.py` and activate its virtual environment. The study ZIP contains documents. Run the command in the Django project. Django creates a separate test database.

```powershell
python manage.py test portal.test_pb02_suggestions
```

Find test_workbook_expected_excluded_and_daily_checks in portal/test_pb02_suggestions.py. Compare the Expected, Excluded and Daily checks sheets in the workbook.

## Reference shelf

Use the first two resources for your first revision session. The other files are available when you need more detail.

- [Sample workbook](../01-Requirements/PB02-Sample-Data.xlsx)
- [Business rules](../01-Requirements/PB02-Business-Rules.pdf)
- [UML diagrams](../02-Design/PB02-UML.pdf)
- [Wireframe](../02-Design/PB02-UI-Wireframe.pdf)
- [Requirements](../01-Requirements/Requirements.md)
- [Developer checks](../04-Testing/Reports/Stage-06-Developer-Test-Report.md)
- [Desktop](../04-Testing/Reports/Stage-05-Screenshots/timesheet-1366.png)
- [Mobile](../04-Testing/Reports/Stage-05-Screenshots/timesheet-375.png)

---

Next, PB-03 records only work the employee chooses to save.
