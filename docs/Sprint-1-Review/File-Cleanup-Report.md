# File and folder cleanup report

Sprint 1 review · 20 December 2026

## 1. What was decided

| Question | Decision |
| --- | --- |
| Which folder layout does the project use? | The layout of PR #12 (`docs/repo-cleanup`): in each PB folder `01-Requirements`, `02-Design`, `03-Development`, `04-Testing`, plus `Planning`, `Overall-Diagrams` and `audits`. There is no second layout |
| Are the study materials kept? | PR #13 removes them from the active repository. They are kept outside it, see section 3 |
| Where do corrections to the documents go? | Into the files at their PR #12 locations |
| What happens to the leave data work (PB-01 criterion)? | It is a Sprint 2 change, kept on the separate branch `feature/pb07-leave-data` until the BA and the Product Owner confirm it. It is not in this documentation, except for a note |

An earlier restructure was made in the working copy: 208 files moved into a different layout. It was **not used**. It would have competed with PR #12. Everything it contained is kept on the local branch `backup/full-working-tree-2026-12-20`, and every correction in it was re-applied by hand at the PR #12 locations.

## 2. What the pull requests do

| | PR #12 `docs/repo-cleanup` → `main` | PR #13 `claude/project-thread-o7wgye` → `docs/repo-cleanup` |
| --- | --- | --- |
| State when checked | Open, draft, mergeable, not merged | Open, ready, mergeable, not merged |
| Files | 431: 388 renamed, 34 added, 2 deleted, 7 changed | 80: 53 deleted, 1 moved, 26 edited (they only lose links to the removed guides) |
| Outside `docs/` | `README.md` and one path in `portal/test_pb02_suggestions.py` (the sample workbook) | Nothing |
| Effect | New folder layout, `Overall-Diagrams`, `Planning` (sprint backlog, Sprint 2 proposal), PB05 folder, BA diagrams and `Originals` | Removes study guides, viva notes, the study ZIPs, `Planning/Study-Plan.md` and two guides in `audits`. Moves one document to `04-Testing` |

All 53 files that PR #13 deletes are study or viva material. None is a requirement, a design, a test report or QA evidence. The full list is in `pr13-deleted-paths.txt` in the study archive (section 3).

The workbook path was checked. `portal/test_pb02_suggestions.py` and `docs/PB02/01-Requirements/PB02-Sample-Data.xlsx` agree, the file exists, and the full test suite passes on a local merge of both pull requests (476 tests, see `Regression-Test-Report.md`).

## 3. Where the study materials are

Outside the repository, in the folder `SmartTime-study-materials-2026-12-20` under the developer's `Backups` folder (it is not in Git and not on GitHub):

| File | Content |
| --- | --- |
| `study-guides-corrected-latest.zip` | 44 files: the latest corrected study guides of PB01 to PB04, PB11 and PB12 (21 of them were changed in this review) and the old study ZIP |
| `pr13-deleted-files-original-versions.zip` | 53 files: the version of every file that PR #13 deletes, as they were on the cleanup branch |
| `pr13-deleted-paths.txt` | The list of 54 paths (the 53 deleted files and the old path of the moved one) |

Both ZIP files were opened and tested after they were written. After PR #13 is merged, a study guide that is still wanted can be restored from them. The study guides that were not changed are also in the history of `main`.

## 4. Documents that were corrected

About 80 Markdown files and 11 PDFs were corrected (details in `Documentation-Consistency.md`). Dated reports keep their text; where a number or a file name was wrong in a live document it was changed, and where a dated report must stay as it was, a short note says what changed later.

## 5. What was moved or added in this review

| Item | Action |
| --- | --- |
| `docs/Sprint-1-Review/` | New folder with this review (7 documents and 2 workbooks) |
| `docs/audits/Six-Feature-Independent-Review.md` | The unfinished review that another session left as a file named `docs/audits` (it has no extension, and a folder with that name is needed). It was renamed and given a note |
| `docs/README.md` | Written for the PR #12 layout |
| Root `README.md` | Links to the new folders, branch names, PB05 and Sprint 2 rows |
| 11 PB12 PDFs | Regenerated from the corrected Markdown, same names |

## 6. What was not touched

- `db.sqlite3` and `db.sqlite3.backup-pb12` (never opened for writing; their hashes were checked before and after).
- `backups/` and `.venv/` (not in git, and never committed).
- The unmerged branch `docs/sprint1-diagrams`: its diagram files are already inside PR #12.
- The BA diagram files. Their problems are listed in `Diagram-Discrepancies.md`; nothing was changed in them.

## 7. Before and after the merge

| Question | Answer |
| --- | --- |
| Is any essential file lost by PR #12 plus PR #13? | No. Renames keep content; the 53 deletions are study and viva material, archived (section 3) |
| Is any document in two layouts? | No |
| Do all relative links work? | Yes, checked on the final tree (`Documentation-Consistency.md`) |
