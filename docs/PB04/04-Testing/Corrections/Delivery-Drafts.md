# Proposed pull request and Jira update

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

**Unpublished drafts.** The proposed GitHub links below depend on the feature branch being published. Use the [local package](../../README.md) before publication.

## Base and delivery order

At verification, `main` is at `1fe2e22`. The earlier corrections at `2116eb2` are separate and are an ancestor of this feature. Review `fix/pre-pb04-corrections` into `main` first. Preserve ancestry where possible. If the reviews overlap, target the correction branch for the PB04 review. Once those corrections land, compare the branches again before retargeting to main. A squash requires checking the combined changes for duplicates. Run the suite against the integrated version.

Obtain the owner’s permission before pushing `feature/pb04-timesheet-submission` to [origin](https://github.com/smart-leave-time/New-Smart-Time). Opening a PR, merging and changing Jira each need their own approval. Never push to main. The following text can be used once the branch exists remotely.

## PR title

**[MPMT-10] Submit and lock a weekly timesheet for manager review**

## Proposed PR body

Employees need to confirm a weekly total and hand it to the responsible manager. After submission the week must be read-only and must appear once in the right manager’s pending list. Related issue [MPMT-10](https://surge-global-team.atlassian.net/browse/MPMT-10).

### Changes

- Show the recipient, recorded breakdown, shortfall, capacity and outstanding suggestions. Allow short weeks and block empty or inconsistent totals.
- Verify employee ownership, CSRF and the signed review again. Save Pending review and matching evidence in one transaction. Retain the read-only staff view.
- Resolve D01 and D02 with model checks, SQLite guards and read-only diagnostics. Protect submitted weeks and reject changed, deleted, duplicate or inconsistent evidence.
- Resolve D03 by including owner, recipient and week in the signature. Resolve D04 with bounded retries and distinct rollback and uncertain-outcome feedback. Resolve D05 by keeping navigation words readable on small screens.

### Database and upgrade

1. Verify the target database. Pause writes and take a consistent private SQLite backup. Verify the backup. Do not edit a previously applied migration.
2. Inspect `python manage.py showmigrations portal` and `python manage.py migrate --plan`. Migration 0007 adds event history. Migration 0008 checks prior evidence, marks known legacy pending weeks and adds six guards. A database already on 0007 only needs the next migration.
3. On an approved target, run `python manage.py migrate`. If the preflight rejects a record, preserve the original, report the discrepancy and investigate before attempting another upgrade.
4. Run `python manage.py migrate --check`, `python manage.py check` and `python manage.py check_records`. Check original data and manager totals after the upgrade. Rehearse any rollback on a disposable copy first. See [migration notes](https://github.com/smart-leave-time/New-Smart-Time/blob/feature/pb04-timesheet-submission/docs/PB04/03-Development/Database-Changes.md).

### Verification

All 314 Django methods passed, including all 286 previous tests and 28 additions. No failures, errors or skips. Four concurrency cases passed 15 consecutive rounds. Chrome recorded 21 workflow observations and 24 page/width combinations. The working upgrade retained all earlier application rows. See the [test report](https://github.com/smart-leave-time/New-Smart-Time/blob/feature/pb04-timesheet-submission/docs/PB04/04-Testing/Developer-Test-Report.md).

[375 px before](https://github.com/smart-leave-time/New-Smart-Time/blob/feature/pb04-timesheet-submission/docs/PB04/04-Testing/Evidence/before-review-375.png) · [375 px after](https://github.com/smart-leave-time/New-Smart-Time/blob/feature/pb04-timesheet-submission/docs/PB04/04-Testing/Evidence/after-review-375.png) · [Locked week](https://github.com/smart-leave-time/New-Smart-Time/blob/feature/pb04-timesheet-submission/docs/PB04/04-Testing/Evidence/after-pending.png) · [Manager queue](https://github.com/smart-leave-time/New-Smart-Time/blob/feature/pb04-timesheet-submission/docs/PB04/04-Testing/Evidence/after-manager.png)

### Limits and review checklist

The current manager relationship controls access. Missing schedules warn, positive current and future weeks remain possible, and historical exceptions require a decision. SQLite is the tested database. Seven development deployment warnings are recorded. No manager decision workflow is included.

- [ ] Review previous corrections and migration order. Confirm existing data and triggers remain intact.
- [ ] Reproduce the 4.25-hour week, denied roles and one matching manager row.
- [ ] Retest all five defects, competing sends, a stale recipient and uncertain commit recovery independently.
- [ ] Execute [manual cases M01–M25](https://github.com/smart-leave-time/New-Smart-Time/blob/feature/pb04-timesheet-submission/docs/PB04/04-Testing/Manual-Testing.xlsx), including a phone, another browser engine, keyboard-only use and connection loss. Attach genuine results.
- [ ] Review business exceptions and record QA acceptance. Recheck the integrated code and obtain merge authority.

## Proposed Jira comment for MPMT-10

The feature is ready for independent review and manual testing. The owner can review and submit a non-empty, consistent week. It becomes read-only in Pending review with matching send history. The responsible manager sees it once. D01–D05 passed developer retests covering storage, history, stale reviews, transaction feedback and mobile navigation.

All 314 Django tests passed, including 286 previous tests and 28 additions. The working upgrade preserved prior application rows. Automated Chrome checks passed. Human cases M01–M25 and independent verification are outstanding. Confirm the missing-schedule, week cutoff, manager reassignment and historical correction rules with the business owner.

[Verification](https://github.com/smart-leave-time/New-Smart-Time/blob/feature/pb04-timesheet-submission/docs/PB04/04-Testing/Corrections/Final-Verification-Report.md) · [QA handover](https://github.com/smart-leave-time/New-Smart-Time/blob/feature/pb04-timesheet-submission/docs/PB04/04-Testing/QA-Handover/QA-README.md) · [Test evidence](https://github.com/smart-leave-time/New-Smart-Time/blob/feature/pb04-timesheet-submission/docs/PB04/04-Testing/Developer-Test-Report.md)

**GitHub PR** — Pending separate permission to publish and open. Add the actual PR URL once created.

**Recommended status** — Review/Testing. Move to Done only when the team’s Definition of Done and release approvals are recorded.
