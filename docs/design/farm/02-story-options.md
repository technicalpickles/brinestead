# Step 2: which story, in what order?

Three candidates, 2026-12-28. Not picked yet. Times are US Eastern unless marked.

## A. The bug that came back
Source: `site/loop.toml`. Dates are UTC. The issues are in a private repository.
1. Nov 10: almanac spots 7 failed calls from Brent and files one issue.
2. Nov 11: a model finds the cause.
3. Nov 12: the fix merges, Josh closes it.
4. Nov 21: it looks like it's back. almanac files it again.
5. Dec 7, after 16 days: farmhand looks, says nothing to build.
6. Dec 9: Josh closes it.

## B. Fixed while I slept
Source: skift sb#12, sb#19, sb#20; github.com/technicalpickles/sb pull requests 58 and 60 (public). Run start times come from run IDs.
1. Dec 26, 5:37pm: a small bug in sb goes in the backlog as a work order, marked for mill.
2. Dec 27: it waits. sb#11 is ahead of it, and mill takes one per repository.
3. Dec 28, 1:11am: things are quiet, so mill claims it, fixes it, runs the tests, and has a pull request up at 1:12.
4. mill stops at a gate only a person can answer.
5. Dec 28 morning: Josh approves at 7:34 and merges at 10:27.
6. 2:32pm: mill starts the next one. Pull request 60 is up at 2:34 and was still open when this was written.

## C. The pile nobody was looking at
Source: docs/vision.md, ADR 0006, skift sb#1 to sb#6, sb#14, sb#15; sb pull request 43.
1. Nov 7: 286 open security alerts across 13 repositories, and nothing turns them into work.
2. By Dec 12: almanac has filed sb's pile six times as it grew, from 2 overdue to 65.
3. Dec 16: one pull request clears all 75 open by then. It wasn't mill's.
4. Dec 26: it merges, 10 days later. Zero open.
5. Dec 26: Josh decides mill may take these from now on, with conditions.
6. Dec 26, 11:56pm: a rehearsal on an alert that's already fixed. mill finds nothing to do, won't fake a commit, and asks Josh.
