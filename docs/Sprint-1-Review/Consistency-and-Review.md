# Sprint 1 consistency and review addendum

> **Manual QA update · 22 December 2026**  
> Nusaiba (QA) manually tested all 158 Sprint 1 cases across seven features. **157 passed and 1 failed.** See the [team summary](../README.md#manual-qa). The original review below records the status at the time of review. Formal sign-off remains separate.

21 December 2026 · Code baseline `5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d` · Current Jira acceptance criteria checked directly for seven stories.

This note accompanies the supplied QA workbooks and diagram PNGs. Where an exported drawing is simplified, use the as-built clarification below. It does not change the Jira acceptance criteria or certify BA/independent QA approval. No application code or deployed database was changed for this sync. The previously supplied final main-branch development review reported 580 automated tests and 35 browser checkpoints passing at its reviewed baseline; these are reported developer results, not a new execution of the 158 manual QA cases. **Update, later on 21 December 2026:** the seven workbooks in the `Test-Cases` folder of each feature now hold the results of an automated browser run, 157 of 158 passed. PB-03 / TC-13 failed: browser Back followed by a second save stores a manual entry twice. See [Test results](../README.md#test-results). Manual QA is still open.

## Traceability by backlog feature

| Feature / Jira | Acceptance coverage | Current behavior / boundary | QA workbook reference |
|---|---|---|---|
| PB-01 / MPMT-6 | Sign in; employee records only; manager's pending team records only; persistence; working schedules | Individual accounts; role-scoped list/access; daily hours available to PB-02; leave-specific data Sprint 2 | TC01–TC22; add explicit working-schedule persistence check |
| PB-02 / MPMT-8 | Weekly suggestions, source references, sample inputs | Draft by selected week; accepted finished meetings and eligible nonfuture Jira activity; blank hours for both overlapping meetings and no positive worklog; no duplicates; no schedule padding; returned weeks editable but no automatic refresh outside Draft | TC01–TC15; verify nonfuture eligibility with dates relative to test day |
| PB-03 / MPMT-9 | Confirm, change, reject or add date/project/hours; recorded hours | Opening hours carried forward once plus confirmed suggestions plus manual entries; rejected/unconfirmed suggestions add zero. Ordinary Draft decisions final; returned correction/reopening belongs to PB-05. Weekly 168-hour cap | TC01–TC16; opening hours also covered in PB-04 TC14 |
| PB-04 / MPMT-10 | Pending review, locked; manager's approval list | Review summary and warnings; positive valid hours; submission transaction; initial Draft send differs from genuine returned resubmission (PB-05) | TC01–TC15; PB-05 TC19–TC20 for returned path |
| PB-05 / MPMT-11 | Approve / return with reason; employee fixes and resends; approved total | Own-team latest real pending submission only; explicit decision confirmation; required nonblank 1–2000 character return reason; legacy imports without submission evidence cannot be decided; immutable history and multiple correction cycles; approved hours counted once | TC01–TC25; add repeated return/resubmission and maximum reason length checks |
| PB-11 / MPMT-56 | Unique project identifier, dates/hours/status; tool links; employee/task allocation and overload warning | Saved environment links (not live API); unique project ID and name; manual tasks and sample Jira task loading; active project assignee rule; ID and name both match sample Jira activity (provisional BA decision); capacity warning does not prevent save; completed projects read-only | TC01–TC41, manual task TC25–27, inactive member TC39–40, identity TC41 |
| PB-12 / MPMT-57 | Sample commits, tasks, meetings, tests no duplicates; status/progress/recent activity; delayed and draft privacy | Collect via manager button or callable command; progress reads project activity not timesheets; task statuses and completion from saved ProjectTask rows; project end date drives Delayed for non-completed project; no per-task due date/registered 15-minute schedule; no live APIs | TC01–TC24; command TC04, dedup TC07, progress TC12–13, delay TC15–17, privacy TC24 |

## Diagram clarifications (read with supplied PNGs)

- **PB01:** manager list is only own team's pending records, not all team timesheets. Daily working schedules remain in scope.
- **PB02:** Calendar and Jira are sample data sources, not live external API actors. Suggestions refresh only in Draft; future activities are ineligible. Returned weeks are open for correction, not regenerated automatically.
- **PB03:** the weekly total is opening + confirmed + manual. Use PB05 for reopening decisions and correcting/removing manual entries on returned weeks; ordinary Draft decisions remain final.
- **PB04:** the shared send workflow is atomic. For a first Draft send, the application records Pending review and the submission in a transaction. For a genuine returned sheet, migration 0018 inserts the new real submission first, sets parent Pending review and captures the snapshot in the same SQLite statement/transaction. Do not model direct returned-to-pending status-only updates as valid.
- **PB05:** the activity diagram already loops to manager review. In the sequence diagram, include the confirmation checkbox and reject attempts for a stale or legacy/non-real submission; capture and preserve each submission snapshot, use the latest submission ID, and repeat the cycle if returned again. The correction reason is required and nonblank (maximum 2,000 characters).
- **PB11:** the revised use case/activity diagrams include manual tasks. The sequence diagram needs an additional manual-task interaction: manager submits a task form, portal validates unique key and optional active project assignee, saves the ProjectTask, and returns the updated page. Links configure environments; they do not connect live tools.
- **PB12:** add the standalone `collect_project_activities` command as an alternative to the manager Collect activity button. The page itself does not collect; collection and monitoring never read employee timesheets. No recurring operating-system schedule is registered/verified. Delayed is a project-level computed flag, not a per-task status. Do not describe submitted timesheets as an input to progress.
- **Overall use case:** seven Sprint 1 features only; label environmental integrations as stored links and sample inputs; leave PB06–PB10 in Sprint 2.

### PB04 / PB05 as-built submission transition

```mermaid
flowchart TD
    A[Employee opens editable week] --> B[Review hours and warnings]
    B --> C{Valid unchanged week?}
    C -->|No| D[Show validation message]
    C -->|Yes, first Draft send| E[Atomic first submission and pending status]
    C -->|Yes, genuine returned week| F[Insert new submission event]
    F --> G[Trigger changes to Pending review and captures snapshot atomically]
    E --> H[Pending review; employee read-only]
    G --> H
    H --> I{Manager decision on latest real pending submission}
    I -->|Approve| J[Approved; count hours once]
    I -->|Return with required reason| K[Needs correction; preserve previous snapshot]
    K --> A
```

### PB11 manual task sequence supplement

```mermaid
sequenceDiagram
    actor M as Manager
    participant P as Portal
    participant D as Database
    M->>P: Submit Add task form
    P->>P: Validate manager project scope, completed status, unique task key and active assignee
    alt Valid task
        P->>D: Save ProjectTask
        D-->>P: Saved
        P-->>M: Updated project task list
    else Invalid task
        P-->>M: Validation message; nothing saved
    end
```

### PB12 collection / monitoring scope

```mermaid
flowchart TD
    M[Manager Collect activity] --> R[Read eligible local sample activities]
    O[Operator collection command] --> R
    R --> V[Validate, match project and deduplicate]
    V --> S[Save project activity records]
    S --> P[Project progress including status and recent activity]
    T[Saved project tasks] --> P
    E[Project end date and status] --> P
    W[Manager opens View progress] --> P
```

An automatically registered 15-minute schedule and live API collection are not shown as working. Opening the progress page is read-only.

## Additional QA checks (planned, not executed here)

| ID | Check | Expected |
|---|---|---|
| PB01-S01 | Reload after sign out/in on clean sample account and confirm the schedule used in PB02 | Own records and daily working hours persist; role scope remains enforced |
| PB02-S01 | Load a week containing sample activities dated after current local date | Future meetings/Jira activity are not suggested; current/past eligible activity unchanged |
| PB03-S01 | Verify historical opening hours and a new zero-opening draft | Opening hours counted once; only confirmed and manual work adds new hours |
| PB04-S01 | Repeat an already successful submission in the isolated QA copy | No duplicate submission; Pending review remains read-only |
| PB05-S01 | Return, correct and resubmit twice; compare each preserved review/history and total | Separate immutable snapshots; only latest real pending submission reviewable; approved hours counted once |
| PB05-S02 | Return with blank or >2,000-character reason | Validation fails; no decision saved |
| PB11-S01 | Verify manual task addition and invalid/inactive assignee, then re-load sample tasks | Active eligible assignee only, no duplicates, project identity stays scoped |
| PB12-S01 | Run command and manager button on a clean isolated sample copy; repeat | No duplicates; page opening does not collect; no registered recurring schedule claimed |

## Open acceptance questions (not silently resolved)

- PB-03: normal Draft decisions remain final; PB-05 implements correction of a genuinely returned week. Earlier pre-PB05 D3 reports describe the older baseline, not the latest behavior.
- PB-11: BA/Product Owner should confirm the provisional strict active-assignee and project-ID + name matching rules, and scope of task editing. Do not change the approved text solely to make the code appear compliant.
- PB-12: BA/Product Owner should confirm that 'overdue items' means projects, not individual tasks (no task due dates). The detailed 15-minute recurring schedule remains unregistered/unverified. Do not mark it implemented.
- All seven manual QA sheets have not been signed off here. Five Jira stories are Done; PB05 and PB12 were Review/Testing when checked. Keep Jira statuses as they are until the responsible team verifies them.

The original diagrams and checklists are traceable to the respective Jira attachments via [File manifest](File-Manifest.csv). This review addendum is the current technical reference; earlier dated reports and editable drawings remain preserved for history/BA revision.
