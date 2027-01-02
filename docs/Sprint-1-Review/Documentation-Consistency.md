# Documentation consistency review

> **Manual QA update · 22 December 2026**  
> Nusaiba (QA) manually tested all 158 Sprint 1 cases across seven features. **157 passed and 1 failed.** See the [team summary](../README.md#manual-qa). The original review below records the status at the time of review. Formal sign-off remains separate.

Sprint 1 review · 20 December 2026 · branch `docs/sprint1-corrections`, built on the merge of PR #12 and PR #13

## 1. Method

1. The code was read first. Every statement in a live document that can be checked in the code (a migration number, a trigger count, a file name, a limit, a message, a status) was checked there.
2. Every change to a document was made at its PR #12 location. Where a corrected file had been moved, the correction was merged into the moved file, line by line, by a script that stopped on every real conflict. 21 conflicts were found and each was resolved by hand: the corrected text was kept, and the PR #12 wording was kept for the lines that only PR #12 had changed.
3. Dated reports (audits, developer test reports, QA handovers of a past date) keep their text and their numbers. A short note was added where a later change makes a statement untrue, so the report is still true for its date.
4. Test numbers are written in one place only: `Regression-Test-Report.md`. Other documents link to it.
5. Where a corrected Markdown file has a PDF copy, the PDF was made again from the Markdown (11 PB12 files). Other PDFs were not changed. They are older than their Markdown twin only where the Markdown file was not changed.

## 2. What was wrong, and what was done

| Problem | Where | Action |
| --- | --- | --- |
| Trigger counts and migration numbers did not include the two migrations of this review | PB11 and PB12 documents, root README | 59 became 62 triggers, and the newest migration is `0016_pb12_linked_ids` on the Sprint 1 branch |
| An inactive team member could be given a new task, and the documents did not say who may receive one | PB11 Data dictionary, Validation rules, tests list; PB11 Requirements keep the approved AC3 and AC4 and list open decisions D1 to D3 | Rule documented as the code behaves, and tested (migration `0015_pb11_active_assignee`) |
| Jira work was matched by project name alone in some cases, and the documents promised ID and name | PB11, PB12 | Now true in the code, and the documents say "ID and name both" |
| REPLACE could skip the delete rules, and the linked record IDs could change | PB12 Business rules R04 and R05, Database design | Documented, with the `recursive_triggers` setting (migration `0016_pb12_linked_ids`) |
| Created and updated dates shown in UTC | PB01 Requirements, Implementation notes | Now Sri Lanka time, in the code and in the notes |
| Opening hours in a weekly total were unexplained | PB03 Requirements, Known limitations, the recorded-work page | Explained in the recorded-work page and in the documents |
| The two loaders (`load_demo_data`, `load_pb02_data`) could attach sample IDs to other data | PB01, PB11 and PB12 notes | The fix of the independent session and the fix of this review are both kept. Notes updated |
| A promised "stored leave data" in PB01 that the code did not have | PB01 Requirements, Data dictionary, Traceability | The claim is removed from the Sprint 1 documents. A note says the leave data is a Sprint 2 change on `feature/pb07-leave-data`. The BA confirmed this on 2 January 2027 |
| "Study guide" mentions in READMEs where PR #13 deletes the guide | PB01 to PB04, PB11, PB12, root README, docs README | Mentions changed to plain text or removed. 75 links to deleted guides became plain text |
| Root README: branch names, the old folder layout, the status of PB05 and Sprint 2 | `README.md` | Rewritten for the new layout |
| `docs/README.md` had the old layout | `docs/README.md` | Written for PR #12 |
| Wrong "last updated" or "current" claims in READMEs | PB03, PB04, PB11, PB12 READMEs | Corrected or dated |
| The backlog criterion "Needs correction" next to a rejected story (PB-05) | `Requirements-Traceability.xlsx` | Listed as a documentation mismatch. The BA decides (`Remaining-BA-Decisions.md`) |

## 3. What was not changed on purpose

| Item | Reason |
| --- | --- |
| BA diagrams, Sprint backlog, Product backlog proposal | They belong to the BA. Problems are listed in `Diagram-Discrepancies.md` |
| Dated audit and QA reports, with their old file names and numbers (for example the 476-test report of PB12) | They record a date. A reader sees in the file name and header when they were written. Old paths inside them are not links; every real link works |
| `Completion-Report.md` of PB03 (the list of the ZIP contents) | Taken from PR #12 as it is |
| PB05 requirements and the Sprint 2 proposal | Not built; no code claims them |

## 4. Checks run on the final tree

| Check | Result |
| --- | --- |
| Every relative Markdown link (and `#heading` target) exists | 144 Markdown files, 840 relative links, 0 broken |
| A search for the old folder names (`Stage-07-Review`, `Developer-Documents`, `05-Study-Materials`, `Study-Materials/`, and so on) in live documents | No hit outside dated reports and a few lines that list historical file names; each remaining hit was read |
| Every PDF that was regenerated has all the words of its Markdown file | 0 words missing, 11 of 11 |
| No local path (for example `C:\Users\...`) inside a PDF or a document | None |
| A file named in the code (`PB02-Sample-Data.xlsx`, `pb02_data.json`, the fixture files) exists at the stated path | Yes |
| Test numbers outside `Regression-Test-Report.md` | Only in dated reports, which keep their date |
| `README.md` and `docs/README.md` list all PB folders and the review folder | Yes |

## 5. What remains open

- The questions in `Remaining-BA-Decisions.md`. They are the BA's and the Product Owner's.
- The diagram problems in `Diagram-Discrepancies.md`. The BA owns the files.
- No QA sign-off exists for PB11 or PB12, and none was written. The QA and BA sign-off templates stay empty.
- After PR #13 is merged, the study materials exist only in the archive outside the repository (see `File-Cleanup-Report.md`).
