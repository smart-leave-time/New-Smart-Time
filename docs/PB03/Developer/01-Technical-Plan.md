# Developer  /  Implementation plan

**Owner** — Sanjay · Proposed design to check against the actual Django project.

1. Start from updated main on a PB-03 feature branch. Run the existing suite and record the baseline. Inspect Timesheet, TimesheetSuggestion, existing migrations, database triggers and the PB-02 week loader.
2. Map each item below to an existing field or propose a migration. Do not erase earlier timesheets or turn PB-01 totals into zero when line items are absent.
3. Check the signed-in employee, sheet ownership and Draft status on every write. Use Django forms and POST with CSRF protection. Validate again on the server.
4. Save decisions and recalculate totals in one transaction. A repeat save must return the existing effect. Handle manual retries separately from intentional new entries.
5. Reload PB-02 suggestions without overwriting decisions. Test the same Jira ID on two dates. Keep original suggested values available alongside edited values.
6. Add form, model and view tests. Check navigation, visible warnings and keyboard use. Re-run PB-01 and PB-02 tests.

## Data mapping worksheet

| Information | Purpose | Verify in the project |
|---|---|---|
| Owner, week and status | Decide who can change a draft | Existing timesheet relationship and edit rules |
| Source type, ID and date | Locate one suggestion | Scope to employee and week |
| Original hours and project | Preserve source evidence | Keep separate from final employee values |
| Decision and final values | Calculate confirmed time | One active contribution per suggestion |
| Manual date, project and hours | Record unsuggested work | Link to draft and prevent replay |
| Recorded total | Keep employee and manager views consistent | Review legacy records and database constraints |

**Migration evidence** — Record actual model and field names, migration ID if needed, before and after counts, compatibility checks and recovery plan. Complete this after inspecting the code.
