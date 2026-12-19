# Retrospective contribution

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Prepared for Miyashi, Scrum Master · v2.6 · 19 December 2026

> **Observations from the development files. They are not the opinions of team members.** The team adds its own points in the meeting.

## 1. What helped

| Observation | Evidence |
| --- | --- |
| Checking the requirements before coding | Checkpoint 01 changed the data source before any code was written |
| Calculating expected results first | The portal and the separate calculation gave the same figures |
| Reusing PB02 and PB11 parts | No new package and no duplicate meeting table |
| Testing every database step on a copy | The real database reached 0014, and the sample loader changed only what the rehearsal had shown |
| Asking another tool for an independent review | It found 13 points, three of them serious, although all 429 tests had passed |

## 2. What was difficult

| Observation | Evidence |
| --- | --- |
| The first design stored meetings twice | Corrected at Checkpoint 01 |
| The first use case diagram collected activity on each page view | Corrected at Checkpoint 01 |
| A task's status cannot be changed on the page, so completion stays low | Decision D-04 is open |
| PB02 stored a project name and no project ID | A reused name could show old work to another manager (F01). Corrected with migration 0012. Load Jira tasks of PB11 had the same weakness and is corrected too |
| Reports said "verified" for more than the tests had checked | 29 corrections in the documents (D01 to D29), and again after the last review (R04, R05, R11, R12) |
| The last review was made by the tool that had written most of the code | An independent review of the current version is still open |

## 3. Ideas to discuss

1. Ask "Where is this data already stored?" in every refinement.
2. Draw the whole workflow before the first page is designed.
3. Let the BA confirm open decisions before the sprint starts.
4. Give QA a fresh test copy as soon as a story is built.
5. Store the ID of a record from another tool, never only its name.
6. Plan an independent review before writing the final report.
7. Try every change on a copy of the real database first. This showed that the sample loader still guessed.
8. Let a second person choose the faults for a fault check. The first set of 42 was noticed completely, a new set showed 7 gaps.

## 4. To fill in by the team

| Question | Entry |
| --- | --- |
| What went well? | |
| What should change? | |
| Actions, owner and date | |
