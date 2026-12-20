# Business logic

| Event | Stored result | Hours |
| --- | --- | ---: |
| Load Week | Refresh untouched suggestions, retain reviewed rows | No change |
| Confirm | Copy valid suggested values to final fields and mark Confirmed | Final duration once |
| Edit | Show an editable form with the original values | No change |
| Save and confirm | Confirm the chosen hours and project together | Final duration once |
| Reject | Preserve the reference and original details, leave final fields empty | 0 |
| Add work then Save entry | Insert one manual row for the save UUID | Manual duration once |
| Cancel | Return to a GET of the selected week | No change |

Monday and Friday JT01 have the same external ID but different dates. A later refresh may change an untouched row. If this happens, a form showing its old version is refused. Repeat decisions cannot change an earlier result.

The user instructed the MVP to offer names from the employee’s own Calendar and Jira feeds and to omit reopening. The new request specifies positive hours and separate intentional manual submissions. No description rule, daily maximum, full revision history or submission process has been supplied. BA review is separate.
