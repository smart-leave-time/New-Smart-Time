# Diagram discrepancies

Sprint 1 review · 20 December 2026

> **Note, 21 December 2026:** this list describes the drawings of 20 December and was written before PB05 was completed. They were replaced by the versions in the `Diagrams` folder of each feature. The files named here are in the [Git history](https://github.com/smart-leave-time/New-Smart-Time/tree/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs).

## What was checked

Every diagram and wireframe in the feature folders was compared with the code of this baseline. The text, the boxes and the direction of every arrow were read for the `.drawio` files. The PDFs and the picture files were read page by page. A reading is not a proof: a drawing can still hide a small error that nobody noticed.

**Nothing was changed.** The original BA images (`Originals/`), the revised BA files (`PB01.drawio` to `PB12.drawio`) and the older team diagrams are exactly as they were supplied. When the BA supplies new versions, check this list again.

The revised BA files were written against `main` at `2f8f6fc`, before the corrections of this review. They agree with the code on the points that were read (see section 3). The older team diagrams (PDF) disagree in the places named below.

## 1. Summary

| Feature | Diagrams | State | Main problems |
| --- | --- | --- | --- |
| PB01 | Use case, activity, sequence (PDF); `PB01.drawio` | Older PDFs mostly right | The sequence shows "Reopen a protected link" outside the main `alt` box. The activity ends after an error although the user can try again. No ER diagram as a drawing (the ER diagram is code in the data dictionary) |
| PB02 | UML (PDF), wireframe (PDF), `PB02.drawio` | Right | Wireframe says "Hours required" and "Overlap"; the portal says **Overlapping meetings**. The wireframe menu has no **My Projects** link; the portal has one. No ER diagram. The editable source of the UML PDF is missing |
| PB03 | Use case, activity, sequence, wireframe (Mermaid), `PB03.drawio` | Outdated in places | The use case is drawn as a flowchart, not a UML use case. "Reopen if D3 applies" is not built. Stale version, duplicate save and the 168-hour limit are not drawn. No ER diagram |
| PB04 | Use case, activity, sequence, ER, wireframes (draw.io and PDF), `PB04.drawio` | Mostly right | The ER diagram has nine correct relationships. In the activity and sequence diagrams some connectors are not attached to a shape. The use case in `PB04.drawio` does not show the review summary and the warnings (they are in its sequence diagram). The team's own `Use-Case.drawio` shows them |
| PB05 | Use case only (`PB05.drawio`, `PB05UC.png`) | Planned, not built | The status is called "Needs correction"; the code calls it **Rejected**. Nothing is built |
| PB11 | Archive of 17 December (named PB011), `PB11.drawio` | Old set outdated | Sequence 2 says "filter by name"; today the project ID and the name must both match. The ER diagram has no client, project type, estimated hours or `JiraTaskActivity.project_code`. Wireframe 02 says client, budget and typed IDs are absent; they exist. Wireframes 04 and 06 show problems that were fixed |
| PB12 | Version 2.5 draw.io and PDF, ER version 2.1, `PB12.drawio` | Mostly right | The activity diagram (page 1) and the sequence diagram (page 3) show a 15-minute schedule that is not registered. Some wireframe notes depend on decisions D-04 and D-12 that are open |
| All | Use case overview (`Sprint-1-Use-Case.drawio`) | Right on the points read | Confirming, editing, rejecting and adding hours are «extend» of preparing a week, which matches the portal. PB05 steps are drawn although PB05 is not built |

## 2. By kind of problem

| Kind | Where |
| --- | --- |
| **Missing diagram** | State diagrams for the timesheet, the suggestion and the project status exist nowhere. ER diagrams are missing as drawings for PB01, PB02 and PB03. PB05 has only a use case |
| **Outdated** | PB11 archive set (sequence 2, ER diagram, wireframes 02, 04, 06). PB03 diagrams (stale version, duplicate save, 168-hour limit). ER diagrams of PB04, PB11 and PB12 lack the later migration columns and tables |
| **Wrong notation** | PB03 use case drawn as a flowchart. Some unattached connectors in PB04 |
| **Shown but not built** | "Reopen if D3 applies" (PB03). The 15-minute schedule of PB12 (the command exists; no schedule is registered). Environment "reference" in a PB11 diagram |
| **Built but not shown** | Opening hours (PB03: shown in `PB03.drawio`, not in the older diagrams). Weekly limit, duplicate-save protection, stale-version rejection. Active-member rule for tasks and the project-ID check for Jira work (PB11). **Delayed** in the project list (PB12 older diagrams) |
| **Database** | The ER diagrams of PB04, PB11 and PB12 do not show: the opening-hours triggers, `ProjectTask` rules of migration 0015, the linked-ID triggers of migration 0016. These are triggers, not columns, so no table box is wrong. Leave data (job type, leave balance, `LeaveRule`, `Holiday`) is drawn nowhere, and it is not part of this baseline |

## 3. The revised BA files

| File | Read | Result |
| --- | --- | --- |
| `PB01.drawio` | Text and arrows | States that leave checks are proposed for PB07 in Sprint 2 and that daily hours stay in Sprint 1. This matches the Sprint 1 baseline |
| `PB02.drawio`, `PB03.drawio`, `PB04.drawio` | Text and arrows | Match the code on the points read: finished and accepted meetings only, hours required for overlaps and Jira work without a worklog, recorded total = opening hours + confirmed + manual, warnings do not block sending. The PB04 use case does not show the summary page |
| `PB05.drawio` | Text and arrows | Planned design. Uses "Needs correction". The code has the status Rejected |
| `PB11.drawio` | Text and arrows | Does not show the active-member rule for tasks, or that Load Jira tasks needs the project ID and the name. Both were added on 20 December |
| `PB12.drawio` | Text and arrows | Delayed is drawn as «extend» of View progress. This matches the code |

## 4. What to do

1. The BA keeps ownership of the BA diagrams. Send them the list above when you ask for new versions.
2. Do not edit the files in `Originals/`.
3. PB11: add the active-member rule and the project-ID matching to the activity or sequence diagram when the BA confirms them (Remaining-BA-Decisions.md, P11-1).
4. Draw the three state diagrams (timesheet, suggestion, project status) before PB05, because PB05 adds transitions.
