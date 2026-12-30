# Step 2 result: the bug that came back

Picked by Josh 2026-12-28, story A in [02-story-options.md](02-story-options.md), with a flag that farmhand is going away. B and C are kept there. Josh didn't say why A won, so that line is still blank.

Dates are UTC. Words are a draft.

| | What happens | Why (everyone sees this) | New here? (the tour adds this) |
|---|---|---|---|
| Open | Josh stops working. Things keep going stale. | I work a day or two in a burst, then it's quiet for about three. | A software factory keeps work moving when you're not at the keyboard. |
| 1. Nov 10 | almanac spots 7 failed calls from Brent and files one issue. | Noticing is plain code. It never calls a model, so it can run all the time. | Brent is my bot. almanac watches things I care about and writes down what needs attention. |
| 2. Nov 11 | A model reads the issue and finds the cause. | Judgment is the part worth a model. | The bot was copying a field from a tool's output back into its input. |
| 3. Nov 12 | The fix merges, and Josh closes the issue. | I decide what merges and what's done. | |
| 4. Nov 21 | The same kind of failure shows up, so almanac files it again. | Closing an issue never hides the next one. | |
| Wait | 16 days. Nothing picks it up. | The worker's machine was only designed on Dec 6. I left the wait in, because hiding it would make this look faster than it was. | |
| 5. Dec 7 | farmhand looks. Different cause, harmless, already recovered. It says to build nothing. | almanac didn't call farmhand. They only meet at the backlog. | farmhand is Claude on a timer. It works when I'm not using Claude, and it only leaves comments. |
| 6. Dec 9 | Josh closes it. | A model's opinion never closes anything. | |

## The farmhand flag
Fact, from docs/roadmap.md lines 114 to 119: mill replaces farmhand's runner. The skill that investigates a report stays and becomes a mill workflow. The homemade runner around it (timers, claim state, case harvesting) goes away once mill's verdicts on the same past cases are as good. As of 2026-12-28 farmhand is still the one doing this job.

Decided by Josh 2026-12-28: it's a visual thing, not a story beat.
- farmhand's place looks like it's moving locations.
- Wherever the farm explains farmhand, that text says so too.

What "moving" looks like is for the storyboard and mood steps. It has to read as "moving, still open", because farmhand still does this job today.

Not picked: a line of narration in the Dec 7 beat; a closing "what's changing" beat. Without the closing beat, skift and mill aren't in the story itself.

# Step 3 notes: storyboard

- Opening, Josh 2026-12-28, on take 3 (just play): it can be disorienting if you aren't ready, and starting it should be very prominent. So no autoplay. Takes 1 to 5 stay on the sheet.
- Opening, picked by Josh 2026-12-28: "start with a welcome page, with the ask. then have a way to pull it up more". Drawn as a welcome page with two start buttons, plus an Explain button that's always there, pauses the story, explains the current moment and leads back to the welcome page. The Explain details are my reading of "pull it up more".
- Josh 2026-12-28: explaining what's happening is different from explaining what the services are. So there are two kinds of help:
  - **What's happening** belongs to a moment. The Explain button gives it, and it changes every beat.
  - **What it is** belongs to a place. Clicking the place gives it, and it stays the same. farmhand's "moving to mill" goes here.
  - The "New here?" column in the story table mixed the two. Sorted: the quiet-day, Nov 10 and Dec 7 notes are "what it is"; the Nov 11 note is "what's happening". Nov 12, Nov 21, the wait and Dec 9 have neither yet.
  - "Show me around", decided by Josh 2026-12-28: first what this all is in general, then the places. It's an intro before the story. Explaining each beat stays with the Explain button.
- Josh 2026-12-28, on the 16-day wait: why are we talking about it? It came from the dates in site/loop.toml, and Claude made it a scene. Claude suggested cutting it.
- Then Josh: "in a way that is a good way to demonstrate how spurty my work tends to be". So the wait is about bursts and quiet, not about nobody coming. Checked against commits by Josh in the local clones, all branches, no merges, by author date:
  - Nov 8 to 12: 38 to 77 a day. Nov 13 to 18: 19 to 56. Nov 19 to 22: 1 to 8. Nov 23 to 30: none at all. Dec 5 to 9: 12 to 38.
  - brinestead alone: 137 on Nov 8 to 12, 4 from Nov 13 to Dec 5, 44 on Dec 6 to 9.
  - Commits only, so a day with none could still have had other work.
  - Don't name the other repositories on the page. Some are private.
- Decided by Josh 2026-12-28: drop "Josh stops working" from the start. The story opens on Nov 10 with almanac noticing. The walking-away picture is reused in the "Show me around" intro, as the problem the farm exists for.
- "Show me around" is drawn as: the problem, the idea in four steps, the places one at a time, then a rewind to Nov 10.
- Moving sign timing, suggested by Claude, not decided: the farm is "today" in the intro and after the story, and the sign is out then. During the story it's Nov and Dec, so farmhand is an empty lot, then brand new, with no sign.
- The ending, Josh 2026-12-28: "I want them thinking about what they can do in their own setup, and what there they have ideas for mine". Drawn as: blank lots asking about your setup, then Josh's open questions, then free roam.
  - Both questions shown are from docs/open-questions.md. Josh picks the final ones.
  - Where ideas go isn't decided. The brinestead repository is public with issues on and discussions off.

## The problem, in Josh's words
Josh corrected this twice on 2026-12-28. First: breakages don't get fixed, and stuff I started doesn't move forward. Then: "it's less what broke stays broke, than we find out stuff is broken". Read as: the trouble is not finding out.

Three things go on while Josh is in bursts:
1. Things break and Josh doesn't find out. **brinestead covers this**, and starts on some of it.
2. What Josh started doesn't move. Drawn as a half-built thing by the desk. Josh: "Add the half built thing."
3. Friction piles up from using dotfiles and plugins. Drawn as sticky notes on the monitor. It grows with use, so it grows in the bursts.

Josh on 2 and 3: "I think it's fine we don't have a brinestead solution. It just means it happens in interactive sessions." So the story says that plainly and leaves them on the desk at the end.
