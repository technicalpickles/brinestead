# The farm

A pixel-art farm that shows how my software factory works, through one real bug. This folder is the design work: notes, drawings, and the scripts that build the pages I review. None of it is on the site yet.

Start with [01-purpose.md](01-purpose.md) for who it's for, [03-story.md](03-story.md) for the story, and [09-build-notes.md](09-build-notes.md) for what's been decided since.

## Build

```bash
python3 review/layout2.py   # layout: 05e to 05f
python3 review/motion2.py   # motion: 06-motion-round-1.html to 06-motion.html
python3 farm/build.py       # story and cast: 09-farm.html and 10-cast.html
python3 review/build.py     # review/1.html to 8.html, each with a note on what to review
```

The storyboard is `04-storyboard.html`. Edit it directly. Anything new about what a visitor sees gets drawn there first, as a frame in the same stick-figure style. Undecided frames get A, B and C versions side by side.

`review/words.py` has the newest words for layout and motion. They go into `site/farm/story.json` when the painted farm gets updated.
