# BA  /  Requirements and decisions

**Owner** — Warun · **Reviewers** — Sanjay and Nusaiba · **Status** — Draft for review

As an employee, I want to confirm, correct or reject suggestions and enter missing work so that my weekly timesheet reflects what I did.

## Proposed acceptance criteria

| ID | Employee action | Observable outcome |
|---|---|---|
| AC1 | Confirm a valid suggestion | It becomes Confirmed and its hours count once. |
| AC2 | Change the project or hours | The saved decision uses the chosen values and preserves the source reference. Apply D1. |
| AC3 | Reject a suggestion | It is marked Rejected, contributes zero and stays rejected on reload. |
| AC4 | Add work manually | A dated entry appears in the selected week with the chosen project and hours. It counts once. |
| AC5 | Try invalid input | Show a clear error and preserve the previous entry and total. |
| AC6 | Reload, sign in again or repeat a save | Decisions persist. One repeated request cannot count twice. |
| AC7 | Try to change someone else’s week or a locked sheet | Deny the write and preserve all data. |
| AC8 | Review recorded time | Count confirmed work and saved manual work once. Exclude unconfirmed and rejected rows. Preserve earlier valid records. |

## Decisions for the BA and team

These defaults make the examples testable. Record the agreed answer before coding the affected rule.

| ID | Question | Suggested default |
|---|---|---|
| D1 | Does saving an edit confirm it? | Use a button labelled Save and confirm. Cancelling leaves the suggestion unchanged. |
| D2 | Which hours are valid? | Require positive hours up to 24 per entry, at most two decimal places and a daily total at most 24. Warn above scheduled capacity. Never fill missing hours automatically. |
| D3 | Can a decision be changed? | Allow reopening a decision while the sheet is Draft. Remove its previous contribution before counting a replacement. |
| D4 | What is a duplicate? | Repeating one save counts once. Separate intentional entries may share date and project. Distinguish repeated Jira tasks by date. |
| D5 | How does a draft reach manager review? | Suggested scope for PB-03 ends at saving a draft. Assign employee submission and define its readiness rules before integrating PB-04. |

**Decision log** — For each ID record the answer, reviewer, date and any affected test IDs. Update the examples if a default changes.
