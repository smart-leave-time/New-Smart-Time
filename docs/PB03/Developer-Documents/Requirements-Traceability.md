# Requirements traceability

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

Test IDs refer to the 56 pending cases shared by the developer and QA workbooks. Code is in portal. The five test modules share the prefix `test_pb03_`. The original Q01–Q18 references are in each case’s remarks. Q17 covers the absence of reopening in this MVP. Q08 distinguishes a warning from an unapproved daily cap.
