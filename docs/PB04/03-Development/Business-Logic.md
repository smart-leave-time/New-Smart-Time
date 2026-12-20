# How time is checked and sent

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

## Eligibility before and during POST

The week page compares its calculated amount with the stored total. The service independently repeats this comparison. A mismatch takes priority over zero time and calls for investigation. A value of 0.00 cannot be sent. PB03 admission enforces positive employee input and the 168-hour weekly limit. Opening work may have no dated item.

The summary shows seven days, separates remaining suggestions from recorded amounts, adds available weekday capacity and warns when recorded time is short. If no schedule exists, the capacity cannot be compared. If a particular day has work and lacks capacity, that day is named. Rejected rows never count.

## Changes between review and submission

The version binds the public and internal sheet keys, status, Monday, employee and user, manager and displayed name, amounts, dated work, source and decision fields, schedule and warnings. GET reads one snapshot. POST resolves data anew. A changed recipient, Monday, amount, rejection or capacity invalidates the old page. A changed owner also loses access. A locked state takes priority over the version check on repeat sends.

## Race and failure outcomes

A valid conditional update changes a matching Draft row, then the event is inserted. A failed write rolls back both. On SQLite a busy attempt before commit can retry the whole operation at most six times in total. A non-lock database error gives feedback without an automatic retry. A lost commit acknowledgement gives neutral guidance on the week page. A successful commit requires no refresh query. Programming errors are re-raised.

[Technical overview](Technical-Overview.md) · [Validation](Validation-and-Access-Rules.md) · [Decision list](../01-Requirements/Business-Rules.md)
