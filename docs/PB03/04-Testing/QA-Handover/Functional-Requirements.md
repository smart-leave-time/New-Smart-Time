# Functional requirements

The user reviews one Monday–Sunday week. Use the cases in [the test sheet](../../Test-Cases/QA-Test-Cases-PB-03-Confirm-or-add-hours.xlsx). The manual case numbers below belong to the [scenarios of 15 December 2026](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB03/04-Testing/QA-Handover/Test-Scenarios.xlsx). Each R number maps to the original PB-03 requirement. P01–P07 are an ordered example.

| ID | Employee result | Criteria | Implementation and test evidence | Manual cases |
| --- | --- | --- | --- | --- |
| R01 | Confirm once | AC1,5 | decide, DecisionTests | P02, P48 |
| R02 | Edit hours and explicitly confirm | AC2,5 | EntryForm, DecisionTests | P03, P10, P45, P49 |
| R03 | Choose own project | AC2,7 | EntryForm, WorkflowTests | P08, P29 |
| R04 | Reject, including unknown duration | AC3 | decide, DecisionTests | P04, P11 |
| R05 | Save dated work | AC4 | add_manual, ManualTests | P05, P27, P43, P46, P50 |
| R06 | Validate and retain attempted input | AC5 | forms, EntryPageTests | P09, P16, P17, P18, P19, P20, P21, P22, P23, P24, P25, P26, P28, P30, P47 |
| R07 | Preserve and recalculate recorded hours | AC8 | recorded_hours, week_summary, ManualTests | P01, P07, P38, P39, P40, P41, P42, P52 |
| R08 | Keep decisions through refresh | AC6 | refresh_suggestions, WorkflowTests | P06, P12, P44, P51, P53, P56 |
| R09 | Prevent replays, allow new saves | AC6 | unique_manual_save, ConcurrentManualTests | P13, P14, P15, P54 |
| R10 | Only own draft, CSRF and POST | AC7 | record_work, visible_timesheets, EntryPageTests | P31, P32, P33, P34, P35, P36, P37, P55 |
