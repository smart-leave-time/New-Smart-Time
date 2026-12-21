# Rules to exercise

| Subject | Expected behaviour in the MVP |
| --- | --- |
| Employee access | Only an active employee on their own existing draft may write. The row must belong to it. GET previews only. |
| Confirmation | Use the displayed suggestion with valid hours. Unknown hours require editing first. A stale or repeated decision cannot overwrite a reviewed row. |
| Editing | Edit opens a form. Save and confirm is explicit. Cancel does nothing. Keep original activity, date, source, project and suggested hours. |
| Projects | The demo combines names in that employee’s own Calendar and Jira feeds. E01 has Internal and Portal. E02 has Mobile. E03 has Analytics. |
| Rejection | Zero contribution. Preserve the row after sign-in, loading and refreshing. No reopening on a Draft. Only a week that the manager returned (PB-05) can be reopened. |
| Manual | Date in the selected Monday–Sunday week, valid project and positive hours. Each newly opened form has its own save identifier. A retry cannot add the same work twice. |
| Time | Two decimal places maximum. Existing weekly limit 168. A schedule warning does not reduce the amount. There is no approved additional daily or per-entry cap. |
| Stored totals | Count the opening weekly amount once plus confirmed final values and manual hours. Undated hours remain weekly only. A week created with Load Week starts at 0.00. Only old weeks such as TS04 have opening hours, and the page says so. Stop on unexplained differences. |
| Locked weeks | Pending review, approved and rejected sheets are read-only. A rejected suggestion does not lock its whole sheet. |

The user clarified project selection, explicit confirmation and exclusion of reopening. Original BA proposals Q08 and Q17 differ on a daily cap and reopening. Flag the policy gap separately. Submission, approval, editing saved manual work and history management are outside this build.
