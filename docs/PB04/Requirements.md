# Employee submission requirements

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

## Purpose and authority

An employee needs to send one week's recorded work to the responsible manager. The employee reviews the hours and recipient first. A successful send removes edit access and adds the week to the manager's pending list.

The two acceptance criteria agree across [MPMT-10](https://surge-global-team.atlassian.net/browse/MPMT-10), the merged product workbook and the revised PB11–PB12 workbook, Product backlog row PB-04. This is a high-priority Sprint 1 story in E3. The completion brief supplies 18 rules. Local evidence does not establish separate BA or QA sign-off.

## Acceptance criteria

1. **AC01** — A successful send displays Pending review. The employee cannot change the week. Verify the employee route, admin, child-entry restrictions, the parent record and the event.
2. **AC02** — The responsible manager sees the submitted week once. Verify the displayed amount and timestamp and deny another team access.

## Flow and boundaries

Start with a signed-in employee and one owned Monday–Sunday sheet. PB01 supplies the reporting relationship. PB02 supplies activities and schedules. PB03 supplies confirmed and manual hours. PB11 continues to manage projects independently. A project assignment by itself does not add time.

Load the draft, resolve work, review warnings, check the manager, and choose Send for review. A positive amount can be short. After success reopen the same week and inspect the manager list. Zero time, discrepancies, unauthorised access and stale summaries must stop the write. Repeating an already successful request must leave one event.

PB05 approval, return with reason, correction and resending are separate. No PB12 or leave behaviour was added. Follow [the rules](Business-Rules.md), [access matrix](Access-Rules.md) and [20 checks](Developer-Documents/Requirements-Traceability.md).
