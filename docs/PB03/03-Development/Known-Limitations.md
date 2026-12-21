# Known limitations and review questions

Updated on 20 December 2026.

- The selector derives choices from all of one employee’s Calendar and Jira names. There is no authoritative assignment list. An employee with neither source has no selectable project.
- No extra daily or per-entry maximum is approved. The existing weekly maximum is 168. A 25-hour example can pass with a warning. Schedules inform the employee. Weekend and future dates within the selected week have no additional ban.
- Older weekly hours have no daily split. Staff cannot change a timesheet in Django admin any more. If a total still disagrees with its entries, the portal blocks further changes and `check_records` reports the week. The application cannot identify work already covered by old totals, see [Recorded hours](Recorded-Hours-Calculation.md).
- Decisions are final on a Draft week. There is no reopening, no change or removal of a manual entry, no reason field and no full decision history. An employee who saves a wrong entry in a Draft cannot correct it alone. Since PB-05, a week that the manager returned can be corrected: decisions can be reopened and manual entries changed or removed.
- Entries store the project name as text, not the project ID. Two projects cannot have the same name at the same time, but after a rename old entries keep the old name.
- SQLite serialises writers. Short lock conflicts retry up to six times. Under continued contention the user may need to retry the same form. A save UUID identifies one intent within a sheet.
- **Open defect (TC-13, 21 December 2026):** after a manual entry is saved, the browser's Back button opens the form again with the old values and a new save UUID. Saving it again stores the entry twice. See [the screenshot](../Evidence/PB-03-TC-13a.jpg).
- The generated-reference collision of the PB-02 report was fixed on 17 December 2026 (D02). The browser still requests a missing favicon. This has no effect for the user.
- Only Chrome and Edge on a desktop were checked, with simulated screen widths. Independent QA, other browsers and real devices remain pending.
