# Who can see or send a week

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

| Actor or path | Read | Send or change | Verification |
| --- | --- | --- | --- |
| Owner employee | Own draft, review and locked week | Only send own eligible draft by protected POST. Changes after send return 403. | T39 T41 T42 |
| Other employee | Foreign summary or detail denied | Send, decision and manual entry denied. | B15 T49 |
| Direct manager | Only pending direct reports in the manager list | No employee submission action and no approval or return in PB04. | B12 B13 T38 T49 |
| Another manager | No foreign list row or detail. Detail returns 403. | No submission for employees. | B14 T49 |
| Anonymous visitor | Redirect to sign-in for protected pages | No authenticated write. CSRF can reject an invalid POST before view dispatch. | T49 |
| Staff with view permission | Admin shows the work breakdown and the latest event | No timesheet add, change or delete actions, including forced admin POST. | T45 |
| Technical operator | Read-only consistency report | No automatic repair. Tests manipulate only disposable copies. | T01–T04 |

## Where access is checked

Django authentication, role_required and visible_timesheets limit reads and writes. A missing reference and a foreign reference give the same denial. Re-reading the employee's account inside the transaction protects against a stale profile. A manager is resolved from the stored reporting relationship. The form supplies the signed version and CSRF token only.

Admin access requires the appropriate Django permission. Administration of accounts remains separate from the read-only timesheet page. Direct SQL access is outside a portal session. The database guards ordinary writes to event-backed work. An operator able to change schema must still be treated as privileged.
