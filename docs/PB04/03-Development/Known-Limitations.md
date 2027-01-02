# Limitations and decisions

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

| Decision for business owner | Current behaviour preserved | Limit or test |
| --- | --- | --- |
| Missing schedules | Warn and allow otherwise valid work. Name missing weekdays with activity if a schedule is partial. | T29 T32 |
| Current week | A positive draft can be sent before Sunday. | Controlled example with 4.00 hours. No cutoff rule was introduced. |
| Future week | A future draft can be sent if positive and consistent. | Isolated 11 January 2027 week at 2.00. Verify with M14. |
| Manager changes after submission | The pending queue follows the current reporting line. History stores sender, time and total. | Do not infer a snapshot of the original reviewer. The BA decided on 2 January 2027 that the current manager approves (M13). |
| Historical exceptions | Legacy weeks have no invented event. Discrepancies are reported and require authorised investigation. | No self-service override, repair or reopening procedure was introduced. |

## Technical limits

- Until 20 December 2026 the SQL command `UPDATE OR REPLACE` could remove an entry of a sent week, because SQLite skips delete rules while it replaces a row. The setting `PRAGMA recursive_triggers` in `config/settings.py` closes this for every Django connection. A program that opens the file without this setting is not covered.
- The guards apply to the SQLite implementation. A different database engine needs equivalent storage checks. A database administrator who drops triggers can still disrupt data. The diagnostic command reports problems without repairing them.
- The service is the supported way to submit. An arbitrary out-of-band state edit on an unsent draft cannot stand in for an authenticated send. An unmarked pending row with no evidence is reported. Reopening a genuine event-backed week is blocked.
- PB05 is built. It approves a week or returns it for correction, and a returned week can be sent again. Each send keeps its own record, and older records stay. PB04 itself never approves or returns.
- Development settings have seven deployment warnings. Public deployment, real network interruption, physical phones, other rendering engines and independent human sign-off remain outside the automated evidence.
- The PB03 manual project list still derives from a person's sample feeds. PB11 membership alone does not provide a manual option. No project-to-week or leave change was made.
