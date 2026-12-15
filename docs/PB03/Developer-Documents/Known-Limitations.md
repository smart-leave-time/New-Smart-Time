# Known limitations and review questions

- The selector derives choices from all of one employee’s Calendar and Jira names. There is no authoritative assignment list. An employee with neither source has no selectable project.
- No extra daily or per-entry maximum is approved. The existing weekly maximum is 168. A 25-hour example can pass with a warning. Schedules inform the employee. Weekend and future dates within the selected week have no additional ban.
- Older weekly hours have no daily split. A staff adjustment that makes the stored total disagree with the entries blocks further writes pending review. The application cannot identify work already covered by old totals.
- Decisions are final in the employee interface. No reopening, manual update or removal, reason fields, full decision history, submission, approval, reporting or leave changes.
- SQLite serialises writers. Short lock conflicts retry up to six times. Under continued contention the user may need to retry the same form. A save UUID identifies one intent within a sheet.
- The existing PB-02 report records a forced generated-reference collision. PB-03 did not change draft creation. The browser still requests a missing favicon. Neither issue was used to relax acceptance checks.
- Only desktop Chrome automation with emulated widths ran. Independent QA, other browsers and real devices remain pending. A merge requires separate review.
