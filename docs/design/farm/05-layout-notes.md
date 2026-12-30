# Step 4: where does everything sit?

Note: "board" and "issue board" in this file mean the forge (GitHub). Josh corrected the name on 2026-12-28.

Layout only. No colors, no pixel art, no palette.

It has to:
1. Show the bursts and the quiet, so the empty desk matters.
2. Hold the half-built thing and the sticky notes where they get noticed.
3. Leave room for words: what's happening, and why.
4. Let you click a place to learn what it is, and wander at the end.
5. Work on a phone.
6. Ideally show where things live: laptop (almanac, farmhand, mill), homelab (Brent, skift), outside (GitHub).

All candidates show the same moment, Dec 7: Josh is away, and farmhand walks to the issue board by itself. 1, 2 and 3 come from the prototype. 4 to 8 are new.

## Josh's reaction, 2026-12-28
"I like the farm map, with the trackers/issues in the center. And maybe my space too? We can account for size to avoid the diagram feel."

So: 1 mixed with 6. Three arrangements in 05b-map-mix.html (A neighbors in the middle, B board in the square with home up front, C home on the hill). Not picked yet. 2, 3, 4, 5, 7 and 8 stay in 05-layouts.html.

Found while drawing:
- Josh as one small figure doesn't show burst versus quiet. Home going dark does.
- Straight spokes to the board look like a diagram. Bent paths and different sizes help.
- "Trackers" is plural. The bug story only uses the GitHub issue board. skift took over on 2026-12-10, a day after the story ends, so it could arrive at the center when the farm catches up to today.
- With the board in the center, the map no longer sorts places into laptop, homelab and outside. That would need another cue, such as ground or fences.

## Josh, later on 2026-12-28
"I like the concept of the house being on a hill, but visually B makes more sense. That might just be a visual tho."

Drawn as 05c-hill.html: B's arrangement, with home on a hill in the foreground looking out over the farm. The words sit where the hill's front slope would be. Waiting on Josh.
- Also checked "today": mill open, farmhand with boxes, skift next to the issue board. It fits on a wide screen. On a phone it's tight, and the "moving to mill" words don't fit, so they'd go in farmhand's description.

## Picked, 2026-12-28: B with home on a hill up front (05c-hill.html)
Josh: "Yeah, go with that."
Why it won: Josh is above the day-to-day and comes down to decide, home is big and close so the lights going out are hard to miss, and work never passes through the house.

Still to settle in layout: how to show laptop, homelab and outside. Options in 05d-where-it-runs.html.

## Where things run, 2026-12-28: yards, plus flags
Josh: "Yards, we could also think of something like flags to signify them in addition to the yard."
Drawn in 05e-layout-final.html, the finished layout at four moments, wide and phone.
- One flag per yard, with a picture instead of a letter: laptop, server, globe for outside. (The first flags idea put a letter on every building, which had to be learned.)
- farmhand's helper carries its yard's flag when it leaves (my idea, Josh hasn't reacted yet).
- On a phone the flag replaces the yard's name. No room for both.
- skift sits just off center, inside the homelab yard, next to the board.

## Keep for the mood step
Josh, 2026-12-28: "I liked the rivers+bridge of the prototype, but that's just flavor for yard."
So the yards' edges can be a river, with a bridge where a path leaves the yard. The layout doesn't change.
For motion: every trip out of a yard crosses its edge at one spot, so a bridge can go there later.
The prototype's version is in ../farm-prototype/views.js, around line 60 (`bridge(...)`), pictured in ../farm-prototype/shots/a-desktop.png.
Today the three laptop paths leave the yard in three places. With a river they'd join up at one bridge first.
