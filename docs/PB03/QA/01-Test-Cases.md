# QA  /  Independent acceptance tests

**Owner** — Nusaiba · All cases pending. Record build, browser, date and tester. Use an isolated test database. Use the BA example for Q01–Q05 in order. Start other cases from an independent known state. Update conditional cases after D1–D5 are agreed.

| ID | Criteria | Action | Expected result | Result |
|---|---|---|---|---|
| Q01 | AC8 | E01 opens 7–13 Dec 2026 on a fresh draft. | Recorded 0.00. Suggestions still visible. | Pending |
| Q02 | AC1 | Confirm Monday MT01. | Recorded 0.50. | Pending |
| Q03 | AC2 | Edit Monday JT01 to 2.50 and confirm. | Total 3.00. Friday JT01 stays unchanged. | Pending |
| Q04 | AC3 | Reject Monday JT02. | Rejected, total 3.00. | Pending |
| Q05 | AC4, AC6 | Add 1.25 hours on Tuesday, sign out and return. | Total 4.25. One manual row. Prior decisions remain. | Pending |
| Q06 | AC2 | Change JT01 project to another permitted project and confirm. | New project saved, original source retained. | Pending |
| Q07 | AC5 | Confirm an unresolved suggestion without hours. | Hours required. No new recorded time. | Pending |
| Q08 | AC5 | Try zero, negative, blank and 25 hours separately. | Each invalid input rejected under D2. | Pending |
| Q09 | AC5 | Add 14 Dec to the week ending 13 Dec. | Date rejected. Neither week changes. | Pending |
| Q10 | AC6 | Double-click confirm and repeat a manual save request. | Each intended action counts once. | Pending |
| Q11 | AC7 | Use E02 to attempt a change to E01’s draft in a controlled test. | No access or change to E01 records. | Pending |
| Q12 | AC7 | Try editing a pending review sheet. | No write. Existing hours preserved. | Pending |
| Q13 | AC7 | Try employee actions as M01 and signed out. | Neither can change employee entries. | Pending |
| Q14 | AC6, AC8 | Reload the week twice after decisions. | No duplicate or reset. Total unchanged. | Pending |
| Q15 | AC8 | Open unchanged PB-01 records and PB-02 suggestions. | Existing totals and role visibility remain correct. | Pending |
| Q16 | AC2, AC5 | Cancel an edit on a narrow screen using the keyboard. | Original values remain. All controls reachable. | Pending |
| Q17 | AC8 | Follow D3 extra check in BA sample. | Expect 1.75 then 3.75 if D3 accepted. | Pending |
| Q18 | AC5 | Exceed scheduled capacity while staying under 24 hours. | Show warning under D2. No automatic adjustment. | Pending |

Record actual outcomes and evidence by case ID in the run log. Mark unexecutable tests Blocked and explain why.
