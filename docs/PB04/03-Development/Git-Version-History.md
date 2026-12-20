# Branch history and delivery

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

> **Update of 20 December 2026.** PB04 was merged into `main` with pull request 6 on 18 December 2026. The text below was written before that.

## Commit ancestry

| Commit | Meaning |
| --- | --- |
| 1fe2e22 | Local and remote main at inspection. Includes PB01, PB02, PB03 and PB11. |
| 2116eb2 | Previous D01–D05 corrections on fix/pre-pb04-corrections. This is the parent of the new feature. |
| 1f3b1ae | Original verified PB04 implementation preserved from the backup, including 0007 and 24 original tests. |
| 1e79498 | Storage protection, compatibility marker, diagnostics and test fixture adjustments. Adds 0008. |
| 08a996e | Signed review, transaction feedback, mobile layout and 28 new regression methods. |

The handover commit containing this file is identified by `git log -1 -- docs/PB04`. Recover exact hashes with `git log --oneline 1fe2e22..HEAD`. The working branch is `feature/pb04-timesheet-submission`. The origin is [https://github.com/smart-leave-time/New-Smart-Time](https://github.com/smart-leave-time/New-Smart-Time). The GitHub branch was absent at inspection.

The correction branch was still one commit ahead of main. Review that branch into main first. To isolate PB04 meanwhile, target the correction branch from this feature. After the correction lands, verify ancestry and retarget PB04 to main. For a squashed upstream merge, check the resulting diff for duplicate changes. Preserve both histories and avoid a force push.

Publication, pull request creation, Jira edits and merge have separate approval checkpoints. See [delivery drafts](../04-Testing/Corrections/Delivery-Drafts.md).
