# Demo and viva guide

Use a disposable QA copy, never a shared sheet. Start `python manage.py runserver`, open the local site and sign in as E01 with privately provisioned access. Load 7 December 2026. The later real clock gives eleven suggestions. The automated cutoff gives nine.

1. Show the original Monday JT01 and Friday JT01. Explain their two dates.
2. Confirm MT01 for 0.50. Edit Monday JT01 to 2.50 on Internal and choose Save and confirm. Show the saved Portal source beneath it.
3. Reject JT02. Enter zero for Tuesday’s manual work to show inline validation. Save 1.25 for Portal. Show Monday 3.00, Tuesday 1.25 and week 4.25.
4. Reload and sign in again. Show the same decisions, saved sheet and dashboard. An original E01 account with only these changes totals 12.25.
5. As M01 show 10.00 pending hours and verify the draft is inaccessible.

**Why use transactions?** An entry and its new total must survive or fail together.

**Why use a UUID?** The same form can arrive twice. Matching its ID protects the first result while allowing two genuine entries.

**Why keep suggested fields?** The original is the evidence. Confirmed values describe the employee’s choice.

**Why can 4.25 and 12.25 both be right?** One is a week. The other includes the 8.00 hours in two earlier sheets.
