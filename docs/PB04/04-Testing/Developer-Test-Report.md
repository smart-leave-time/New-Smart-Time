# Developer test results

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

**314 of 314 passed, including all 286 baseline test identifiers.** The 28 new tests cover the five correction areas alongside browser automation for D05. This is a local developer result. No human acceptance is recorded.

[Command results](Evidence/command-results.txt) · [314 methods](Evidence/automated-tests.txt) · [PB04 test IDs](Evidence/submission-tests.txt) · [Chrome checks](Evidence/browser-verification.json) · [Migration evidence](Evidence/migration-verification.txt)

## Commands and environment

Windows, repository virtual environment, Python 3.14.6, Django 6.0.11 and SQLite. The suite created and destroyed Django's isolated in-memory database. Browser and fault experiments used separately migrated in-memory databases. Reversal was performed only on temporary copies.

| Command | Exit | Observed result |
| --- | --- | --- |
| `python manage.py check` | 0 | No issues |
| `python manage.py makemigrations --check --dry-run` | 0 | No changes detected |
| `python manage.py migrate --check` | 0 | No pending migrations |
| `python manage.py showmigrations` | 0 | Eight portal migrations applied |
| `python manage.py test --verbosity 2` | 0 | 314 unique passes |
| `python manage.py check_records` | 0 | 11 weeks and 4 projects with no discrepancies |
| `python manage.py check --deploy` | 0 | Seven development configuration warnings |

## Results

| Run | Start in Colombo | Passed | Seconds | Failures / errors / skips |
| --- | --- | --- | --- | --- |
| Before corrections | 2026-12-17 20:52:50 | 286 | 43.823 | 0 / 0 / 0 |
| Corrected run | 2026-12-17 21:01:08 | 314 | 38.428 | 0 / 0 / 0 |
| Repeat | 2026-12-17 21:01:50 | 314 | 38.522 | 0 / 0 / 0 |
| Committed application | 2026-12-18 07:30:36 | 314 | 43.508 | 0 / 0 / 0 |
| Final plain test | 2026-12-18 | 314 | 36.715 | 0 / 0 / 0 |

| Group | Baseline | Added | Passed | Failed |
| --- | --- | --- | --- | --- |
| PB01 | 57 | 0 | 57 | 0 |
| PB02 | 67 | 0 | 67 | 0 |
| PB03 | 54 | 0 | 54 | 0 |
| PB11 | 51 | 0 | 51 | 0 |
| Corrections | 33 | 0 | 33 | 0 |
| PB04 | 24 | 28 | 52 | 0 |
| Total | 286 | 28 | 314 | 0 |

The post-correction run, its repeat and the committed application run cover the same 314 methods. The 52 PB04 methods comprise 24 preserved and 28 new cases. The new tests include 13 storage guards, four integrity diagnostics, six stale-review cases and five failure-recovery cases. See the [workbook](../01-Requirements/Requirements-Traceability.xlsx) for every method.

## Additional exercises

The two PB04 concurrency tests and the two PB03 concurrency tests ran together 15 times. All 60 repeat executions passed. These do not increase the unique count. The race assertion rejects an edited amount being accepted under an old confirmation. Both a normal single send and the simultaneous-send case produced one event.

Chrome 159.0.8154.59 ran 21 workflow observations. E01 submitted 4.25. The employee was locked after reload and re-login. M01 saw one new row and 14.25 combined. M02 and E02 were denied. New recipient and week, another editor, an invalid version, an injected database failure, an opening-only submission and a second window were exercised. The form works without JavaScript in the earlier baseline check. Chrome measurements after the correction covered draft, review, submitted week and manager queue at 320, 375, 390, 768, 1024 and 1366 px. All 24 combinations had zero document overflow, intact words, visible targets and no measured overlap. The tab sequence was checked at all six widths on the review page. The browser harness used scripted interactions and a new sample set. The final successful run supersedes two aborted harness attempts.

## Deployment assessment

`check --deploy` exited 0 with security.W004, security.W008, security.W009, security.W012, security.W016, security.W018, security.W020. These flag HSTS, HTTPS redirection, development secret, session and CSRF cookie settings, debug and host configuration. The ordinary system check had no findings. Configure production separately and recheck against the [Django deployment checklist](https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/). No public deployment was attempted. No secret values are included.

## Evidence limits

The test suite uses simulated database failures. The browser used Chrome on Windows with emulated widths. Human readability, physical device behaviour, keyboard-only completion, connection loss, another engine and independent acceptance remain open in the [manual workbook](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB04/04-Testing/Manual-Testing.xlsx). No independent pass, live integration or production readiness is claimed.


## Repeat D05 measurements

Use the isolated demo and a desktop browser with responsive mode. In each of the draft, review, pending week and manager list pages, apply each of the six recorded widths at 812 px height. Wait for layout. This is the layout measurement function executed by the automated browser run, with an assertion for a single viewport. It reads the current page without submitting any form.

~~~javascript
const measured = (() => {
     const items=Array.from(document.querySelectorAll("nav a, .topbar button"));
     const boxes=items.map(i=>i.getBoundingClientRect());
     const words=[];
     for(const i of items){
       for (const node of i.childNodes) if(node.nodeType===3) for(const word of node.textContent.matchAll(/\S+/g)){
         const r=new Range();r.setStart(node,word.index);r.setEnd(node,word.index+word[0].length);
         if(new Set(Array.from(r.getClientRects(),x=>Math.round(x.y))).size>1) words.push(word[0]);
       }
     }
     return {overflow:document.documentElement.scrollWidth-innerWidth,split:words,
       visible:boxes.every(a=>a.width>0&&a.height>=42&&a.left>=0&&a.right<=innerWidth),
       overlap:boxes.some((a,i)=>boxes.slice(i+1).some(b=>a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top))};
   })()
console.assert(measured.overflow === 0 && measured.split.length === 0 &&
    measured.visible && !measured.overlap, measured)
console.table(measured)
~~~

The measurements check text nodes directly inside the top-bar controls, positive widths, at least 42 px height, horizontal fit and pairwise overlap. Also check tab order, text visibility, focus, sign-out and activation manually. A physical mobile result cannot be inferred from this measurement.
