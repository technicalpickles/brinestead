# Step 7: build

- `farm/story.json` is the story: words, who goes, what they carry, timing, stops, what's lit. Change it and nothing else for a story tweak.
- `farm/farm.html` is the farm: art, light, player, tweak panel.
- `python3 farm/build.py` writes `09-farm.html`. `python3 farm/build.py paste.txt` first saves pasted tweaks ("Farm changes: {...}") into story.json.
- Josh, 2026-12-28: "How much are we building this so it's easy to tweak without having to rebuild stuff constantly?" and "which sprites to use for what". So: "Tweak this moment" on the page. Edits stay in that browser until copied out.
- Not in the panel: new moments, other places to go than the forge, notes count, errors on Brent, which buildings are there. Those are in story.json. Building positions and the art are in farm.html.
- From the previs note in the vault: keep where characters go loose for as long as possible.
- Before the real site: hide the tweak panel from visitors, self-host the font, and check story.json the way site/loop.go checks loop.toml.

## The cast page
Josh, 2026-12-28: "I'm more looking for something that has all our characters and motions to look through with different versions. The motion test was pretty abstract."
- `farm/cast.js`: 14 motions, three versions each. The first is what the story used at the time. `farm/cast.html` is the page. build.py writes `10-cast.html` with the farm's own art.
- Picks come back as text ("Farm cast picks: ..."). Next: put the picked versions into farm.html, so the story uses them.
- The step we skipped: an animation test per character, between the design and the scene. The previs step only covers timing.

## Reviewing from the start, 2026-12-29
Josh wants to review every stage from start to end and comment on each page, so things get fixed at the earliest stage that owns them.
- `python3 review/build.py` writes `review/1.html` to `8.html`: storyboard, layout, motion, moods, blends, day into night, cast, story. Each gets a yellow note: what to comment on here, where other comments go, and what changed later. Links are in `review/urls.json`. Run `farm/build.py` first if the story or cast changed.
- These are what's on the artifact pages now. Publish from `review/`, not from `09-farm.html` or `10-cast.html`, or the notes disappear.
- Found in the comparison, not fixed: "Today" says the half-built thing is on the desk but it's drawn outside; on Dec 7 "build nothing" covers the helper's flag; the yard names are gone from the painted farm; the intro and ending in the storyboard don't have mill and skift; nothing says farmhand is "still open".
- Nothing has been fixed yet because the fixes depend on Josh's comments. Read comments in page order, 1 first.

## Storyboard comments, round 1 (2026-12-29)
Ten comments from Josh. `04-storyboard-round-1.html` is the page Josh commented on; `review/round2.py` turns it into the current `04-storyboard.html`.
- Done: the story in short on top, one card per step with its name above, new figures in the cast's shapes, "things break, and it's a while before I find out or fix it".
- Later, in skift: visitors keep notes and copy them to their own agent.
- Drafts waiting on Josh: the whys for Nov 11, Nov 12, Dec 6, Dec 7, Dec 9. Once agreed, they go into farm/story.json too (Dec 7 and Dec 9 replace lines there now).
- The rule behind Dec 9, "a model's opinion never closes anything", is still true in docs/vision.md. Josh says it isn't the why: "We're still figuring it out and building trust in the system."
- Dec 9, Josh in chat: "I've watched it be right enough times is about right, but also when it is becoming tedious or annoying to approve and merge myself". Redrafted around that. "Code can check the answer" is out of the why; it's still the rule in docs/vision.md. Nov 12 gained "For now" to set it up.
- Dec 9 AGREED by Josh 2026-12-29: "farmhand can say it's fine to close, but I'm still the one who closes it. Once I've watched it be right enough times, and checking has turned into a chore, I'll hand that off too." Not in farm/story.json yet; carry all five over together. Still drafts: Nov 11, Nov 12, Dec 6, Dec 7.
- Nov 12: Josh picked "merged isn't fixed" as the reason. Also: "i am coming around to it being handled or verified independently because it is tedious", a future move that "needs more to help verify". The last sentence of the draft covers that and Josh hasn't seen it yet. It also gives Dec 9's "hand that off too" something to refer back to.
- Not in the story yet, from the same message: Claude keeps asking Josh to do things it could do itself, because of how it's prompted. Could be one of the sticky notes on the desk (friction from Josh's own tools).
- Nov 11 and Nov 12 AGREED by Josh 2026-12-29, as worded on the storyboard. Still drafts: Dec 6, Dec 7.
- Dec 7 draft no longer says "almanac never has to change": moving farmhand's job to mill also means almanac files to skift instead of GitHub.
- All five whys AGREED 2026-12-29. Dec 6 per Josh: bursts "just happen", so the line no longer talks about waiting for one. `review/whys.py` holds the wording and put it into farm/story.json and 06-motion.html.
- Reading time: the why only shows once the movement stops, so a moment now stays up long enough to read the why alone (up to 13s, was 8s). Same rule in farm/farm.html and 06-motion.html. Nov 12 is the longest, about 12s.

## Layout, round 2 (2026-12-29)
Josh asked to pull forward anything from the storyboard. `review/layout2.py` builds `05f-layout-round-2.html` from 05e; 05e is unchanged.
- From the storyboard: its figures, one card per moment, a short "what you're looking at", a key, issue cards, the half-built thing under the desk. Brent's path to the forge is gone.
- Real words from farm/story.json, phones at about life size.
- Suggestion, not agreed: Explain sits above the farm, and its answers (and a clicked place's) replace the words, so nothing covers the farm. The storyboard draws them as bubbles over the farm.
- For the painted farm: check that eight notes fit on a phone, and that Claude's flag doesn't cover an issue at the forge.

## Pulled back to the storyboard (2026-12-29)
Josh: "Did we check if there's anything to pull back? Like the phone usage." `review/round3.py` runs round2 and then adds what later steps settled. Run round3 now, not round2. Order: round3, layout2, build.
- Settled later, now on the storyboard: mill and skift (six places), dark house when Josh is away, the three Next turn stops, dates flipping instead of commit bars, no gate on Nov 12, "I" instead of "Josh", Dec 7 no longer says Brent recovered.
- Out on the phone: Josh's idea from the mood step, never on the storyboard or the layout. SUGGESTED, not agreed: its own moment after Dec 9, dated Today. Not in farm/story.json. Nothing in the record says a step of this bug came from a phone.
- If it goes in, "Those get done when I sit down" (Today) and "The rest still happens when I sit down" (intro) need another look.
- Josh corrected the phone moment, 2026-12-29: "Some of the burst is while i am on the phone. The house is me at the computer, which means it needs to be in the laptop. I might wander away from the house, but the attention is still on. It would also show that my claude sessions are running there." This replaces the separate "Today" moment above, and the dark house with a lit screen from the mood step.
  - The house is the laptop. Lit: Josh is working, at the desk or from the phone. Dark: Josh is away.
  - The laptop's yard now wraps around the front of the layout to include the house. The house itself hasn't moved.
  - Out on the phone is on Nov 11, with Claude in the house. The date is Claude's pick, not agreed. The words don't say that Josh did this step from the phone.
  - Still to do on the painted farm: rivers and yards around the house, a lit house when Josh is out (farm.html's `out` paints it dark), Claude in the house, and `me: "out"` on Nov 11 in story.json.
- Josh, 2026-12-29: "I guess we can think of laptop as more an area than a single building. The house would be me when i'm working at the machine, it might be interactive sessions". So this corrects "the house is the laptop" above: the laptop is the yard (almanac, mill, farmhand, the house), and the house is Josh's interactive sessions. The drawing didn't change, only the words.
- Josh, 2026-12-29: "We can also think of things aside from just rivers, like other natural boundaries". Six drawn on the layout page: rivers, hedges, trees, higher ground, different ground, a hedge plus a river. Claude suggested the last. Waiting on Josh.
- Also waiting on Josh: Nov 11 for the phone; "Those get done in my interactive sessions, when I'm around to steer." (Today); "The rest still happens in my interactive sessions." (intro); where Explain's answers go.
- Josh picked a combination, 2026-12-29: "I think we can use a combination of them, ie river, hedges, trees, different color ground and/or texture". Drawn on the layout page as "The edges, together", day and night, wide and phone. Claude's split, not agreed yet: hedge = around the laptop's yard; river = another machine, bends around the homelab; trees = outer edge of the farm; ground = grass (laptop), dirt (forge), stone (homelab). At night the hedge is the faintest of the four, so it needs a light outline when painted.
- No hill, 2026-12-29. Josh: "I thought we got rid of the hill, since it's part of the laptop setup?" Removed from the layout, words and drawings. The house stands on the laptop's grass with a short straight path to the forge. The painted farm still has the hill, so it goes when that gets repainted, along with Josh standing on it with his phone.
- Josh agreed the layout, 2026-12-29 ("Yeah, it looks good"): no hill, laptop as a yard with the house in it, and the hedge/river/trees/ground split. Still open on this page: where Explain's answers go.
- Explain, 2026-12-29: Josh picked A. The answer takes the place of the words under the farm, and the place it's about lights up. Next: "Update in both directions".
- Josh, 2026-12-29: "Only update the docs to the left and right of the one we are." So storyboard (round3.py) and motion (motion2.py, from 06-motion-round-1.html) are updated for the agreed layout and Explain A. The painted farm, cast and story are NOT updated; each gets done when the review reaches the page before it.
- Changed in storyboard and motion words, not confirmed by Josh: "Those get done in my interactive sessions, when I'm around to steer." and, storyboard only, "The rest still happens in my interactive sessions." Not in farm/story.json yet.
- Motion: seconds are unchanged, but the walk from the house to the forge is much shorter now, so it looks slower.

## Motion comments, round 1 (2026-12-29)
Six comments from Josh on the motion page. The ones about the story go into the storyboard first: `review/round4.py` runs round3 and then adds them. Run round4 now, not round3. Order: round4, layout2, motion2, build. The six threads on the page are still open.
- Half-built things. Josh: "Half built things could be anything, even the brinestead. We can probably find ones that are open source, or find examples." Then: "Yeah, those three work, update the storyboard first". The three, all public:
  - brinestead closing its own tasks (technicalpickles/brinestead#38): opened Nov 11, merged Dec 9 UTC.
  - farmhand: first commits Nov 9 as almanac-work, scheduled Nov 11, last worked a case Nov 19 (launchd's `gh` waited on a vault approval), moved to its own VM Dec 6. So "I build farmhand" on Dec 6 was wrong. Sources: commits 2d2e22b, bfc5c73, bef1dea and docs/design/2026-12-06-almanac-runner-vm-design.md.
  - secret redactor (technicalpickles/pickled-claude-plugins#180): draft since Nov 10, last commit Nov 13, still open.
- Nov 10: the dashes ran from Brent to almanac in motion. They should run from almanac to Brent. The storyboard drawing was already right; only its words changed.
- Nov 12: the fix is already at the forge. Josh walks over with nothing in hand, merges it and closes the issue.
- Dec 6: Josh wants to see farmhand being built. Walls, roof, light. The mill line is in the why. mill's first commit is Sep 8; docs from Dec 8 say it had no rule for holding off during a burst and needed host roles nothing here had. No record found from Dec 6 itself.
- Dec 7: names the issue from Nov 21, lights it up, and says how it relates to the first one. "nothing to build" replaces "build nothing".
- Josh said yes to the three things. The new wording was shown in chat or on the page, and not confirmed line by line.
- NOT done yet: layout, motion, farm/story.json, the painted farm and the cast.

## Storyboard comments, round 2 (2026-12-29)
Josh: "left comments, but overall looks good". Two comments: something on the Nov 10 card is missing from the legend, and "not sure this is the right story? ... we need to get a consistent story for farmhand".
- Legend: added failed call, sticky note, half built.
- farmhand, from the launchd logs in ~/.local/state/brined-almanac/almanac-work: between Nov 12 and Dec 6, 440 starts failed because `gh` couldn't get past the vault approval, 141 skipped because Josh was working, and 2 runs finished (Nov 19, Dec 6). It was stuck from the first night. The earlier line here and in chat that it "got stuck Nov 19" was wrong, and so was "nothing told you": a session on Nov 12 had already found the cause and was waiting on Josh.
- The one story, same on every page: it's Claude on a timer, it looks into issues while I'm away, and only leaves comments. Half built in November because it needed me there to approve its GitHub access. Finished Dec 6 with its own login. Now moving to mill, still open. Not confirmed by Josh yet.
- `review/words.py` holds the changed words. Layout and motion read it. Merge it into farm/story.json when the review reaches the painted farm.
- Layout and motion now have all six motion comments in. Dec 6 is 6.5s in motion, was 4.5s. Painted farm, cast and story are still untouched.
- Motion comment, 2026-12-29, on Nov 11's "A model reads the issue": "which model is this? or is it a coding harness? is it automous, or am i driving it?" Answer from the transcripts: Claude Code in the desktop app, Opus 5.5, a session Josh was driving. Josh asked it to work through the open issues, it started one helper per case, and a helper found this cause by itself (session 5bbfd00d, comment 2026-11-11 22:25 UTC). Not farmhand, not on a timer. Words now say so on storyboard, layout and motion. The agreed why changed one word: "a model" is now "Claude".
- Same sessions, Nov 12: Josh told Claude to merge, then to close. "I merge it and close the issue" is Josh's decision, with Claude doing it.

## Motion comments, round 2 (2026-12-29)
- "def want to refer to it as an agent here" (Nov 11 why): now "so that's where I use an agent."
- "is this an unattended claude fixing it, or me w/ an agent" (Nov 12): Josh with an agent. Interactive session e62bd2ce, "get it to a pr", then Josh said to merge, then to close.
- "need to give context on why" (Dec 9): farmhand's comment on 2026-12-07 found one harmless failed call that Brent got past, and Josh closed on that.
- Josh in chat: "'mostly' seems to be doing a lot, it wasn't doing anything when unattended". Right. Both runs that finished on the Mac (Nov 19 and Dec 6) logged "human approval required" then "approved". Unattended runs that worked before the Dec 6 move: zero.

- Order changed, 2026-12-29. Josh: "did we give feedback on the cast yet? shouldn't that be before the repaint?" So Cast (7) comes before the repaint and Day into night (6). Motion agreed ("movement is good"). Originals of 07c, 08, 09, 10 and farm/ are in backup-before-repaint/. Two motions added to the cast: I build farmhand, farmhand needs my ok.

## Cast, round 1 feedback (2026-12-29)
Picks pasted by Josh: Walking: Shuffle. At my desk: Types. An issue goes up: Slaps on. An issue gets closed: Check gets stamped on. Brent has trouble: X marks puff out. I build farmhand: Dust cloud, then done. farmhand needs my ok: Claude waits outside. mill turns: Turns only when it has work. Plus 13 comments on the page. `farm/cast.js` is now round 2; round 1 is in git.
- Fixed: legs at the desk, terminal on the screen, no sip, thinks now and then and walks around the desk; my head stays inside the house window (fixed in farm.html's `house()`, 07c-farm.html still has the old one); doubled hands (phone, hammer) come from drawing an arm over a body that already has it, so use `FREE` in cast.js.
- Combined as asked: walks out plus fade to dark; reads side to side plus gets it; slaps on plus a pin; walks and scrolls plus stopping.
- Carriage. Josh: "i hd imagined this carting me around when i'm driving it, vs the pickle jar when it's automous maybe?" Four things to ride in, and three ways to show Claude on its own. This replaces "Claude has the carriage" once picked. Note the jar already means plain code, so using it for Claude alone would give it two meanings.
- Plain code: "different means of automation". Six ways, all with the jar.
- almanac. Josh: "a collection of state of things in one place ... it's more like this is the building that writes and publishes it". The weather tower and telescope go. Three buildings to pick from. Once picked, check the words on the earlier pages for the tower or telescope.
- farmhand packs up: boxes gone, and the arrow was wrong. mill is above farmhand in both layouts.
- NOT done: anything outside the cast page and `house()`.

## Cast, round 2 feedback (2026-12-29)
Picks pasted by Josh, with notes. Settled: Walking, An issue gets closed, Brent has trouble, farmhand needs my ok, I build farmhand, Looking into an issue, farmhand packs up (Sign to mill). Round 3 redraws the rest:
- **Who rides is who's driving.** Josh: "i am thinking it's dragging the picklejar, because the code (timer?) is what is driving it". Me in my desk chair when I'm driving, the jar with a clock on it when a timer is. The jar still means plain code everywhere. This replaces the carriage.
- Plain code on its own: the jar with a propeller, higher off the ground, issue hanging under it.
- almanac: dials and a paper strip, plus the open book sliding out on the right and going back in to be updated.
- Phone: both ways of holding it. In front while walking, held out when stopped.
- Desk: Josh spotted that the walking legs are too short for the desk. The desk is lower now and uses the walking body.
- Leaving: starts fading once I'm out of the door. Issue: smaller pin, already in when it lands.
- mill: a pull request goes up at the forge after it turns. Matches docs/mill-tick.md: gated-quick-fix opens one and a person merges it. mill still does nothing in the bug story, so this is for Today only.

## Cast, round 3 feedback (2026-12-29)
Josh: "much better", with one note, on I build farmhand: "probably needs to show me below the hammer? or at least the arm? ... should start swinging hammer a few times before full dust mode. also can put down the hammer when done". Round 4 does all three. Everything else is settled, so the repaint can start.

## The repaint (2026-12-29)
- One painter for the farm now: `farm/scene.js`, with positions, ground, hedge, river and the house. `farm/build.py` puts it, the art from `farm/farm.html` and the helpers from `farm/cast.js` into `farm/day.html`, and writes `07c-farm.html`. Don't edit `07c-farm.html` by hand.
- Day into night (6) goes first. The story (8) moves to the same painter once Josh is happy with 6.
- The house is open at the front, using the desk from the cast. Two half-built things sit under the desk, and one is finished by Today. farmhand's lot is half built until Dec 6.
- When Josh is out on the phone, the house stays lit with Claude in it.
- `shoot-day.sh` takes stills of page 6.
- Josh on page 6: "is this supposed also be the sun in the night time? it's probably the moon and needs to be somewhere else in the sky". Night has a pale crescent moon now, high on the right. The sun is only there by day.

## The story on the new farm (2026-12-29)
Josh on page 6, after the moon: "it looks good otherwise". So the story moved over.
- `farm/farm.html` keeps the art and the player. The scene comes from `farm/scene.js` and the people from `farm/cast.js`. Buildings that move are painted apart from the still picture (`live`).
- `review/words.py` is merged into `farm/story.json`. The words live in story.json from now on.
- Who makes each trip: `code` (propeller jar), `timer` (Claude pulls the jar), `claude`, `me` (walks), `ride` (Claude pulls my chair).
- My calls, for Josh to check: Nov 11 Claude goes alone, with no jar and no chair, because Josh is driving from the phone. Nov 12 Josh rides the chair, since it came out of a session they ran. Dec 9 Josh walks. The jar and Claude no longer carry a yard flag.
- Dec 6 is longer than on Motion (9.6 seconds, was 6.5) to fit the hammering. Today is 7.2 seconds (was 3.5) to fit mill's turn and its pull request.
- `shoot-story.sh` takes stills: `<beat>:<seconds>`.

## Josh's twelve comments on the Story (2026-12-29)
Josh: "it is looking good. it is mostly animation bugs spotted", then "make sure we are trying the changes at the right level". So each one was changed on the earliest page that owns it, then carried forward.
- Storyboard: driving from the phone means Claude pulls the phone, with Josh on it (`phone`). Claude asks "confirm? someone? anyone?" and gets sad. A bubble shows Josh somewhere else while away. almanac reads Brent's logs, drawn as pages flying back, in place of the yellow beam. That's true: it reads Brent's saved sessions.
- Layout: a road out to the right. The bridge is there from the start; the painting had left it out until skift arrived. Every place has a road from the first day, used or not (Josh: "i'd expect to have roads to connect stuff in general, even if they aren't used"). That includes the empty lots, and Brent, who never goes to the forge.
- Motion: almanac's jar waits on a pad, and farmhand's waits on its cart. Nothing comes out of a wall any more.
- Cast: three kinds of gauge, an octocat on the forge, a new walk around the desk.
- Painting: chimneys, antennas and almanac's path now touch what they belong to.
- Story: people pass behind the house once they are above its doorstep, and carts leave from beside it.
- "Doesn't cross the bridge" and "not attached" had no spot saved with them. These are Claude's best guesses.

## After the second look at the Story (2026-12-29)
- Josh, on the phone cart: "looks like my head in a jar. needs to be smaller, and look more like a phone call or something". Cast now has three small ones to pick from. The story uses "A call, ringing" until there's a pick.
- Josh, on the bubble: "perfect". Couch, coffee and a walk stay.
- Josh, on the Story: "now it looks like i'm walking on the back wall. think floor needs to be a different color". The floor was a two-pixel strip, so the path behind the desk was on the wall. It's now a plum floor, deep enough for the whole walk.
- Two older Cast comments had been missed: "need a keyboard, if going to be typing" and "make it a coffee cup". Both are on the desk now.

## Cast round 7 (2026-12-29)
- Phone: Josh picked "On its back, no cart" ("perfection"). So Claude has the call on its back on the Storyboard, Motion and the Story too.
- Chair: "looks like i have no lap for the laptop now?" I sit with my thighs toward you now, and the laptop rests on them.
- Walk: "more like the shuffle, this looks weird". The shuffle is now the only walk: phone, desk, bubble, and leaving the house.
- Thinking dots: white with a black edge, on the wall beside my head, so they clear the roof and my hair.
- "Doesn't cross the bridge" and "not attached" were read right. Josh confirmed both.

## Getting it onto the site (2026-12-29)
- The live page already tells this story: "One failure, twice around" is the same six steps. That section stays, and links to the farm.
- DECIDED by Josh 2026-12-29: today's front page stays, and links to the farm at `/farm/`. "How it works" on the farm goes back to the front page.
- The farm's source lives in `site/farm/`. `site/farm.go` builds the page visitors get, and `farm/build.py` builds the review pages from the same files. The words in `site/loop.toml` are still separate.
- Welcome 1C and ending 13C, picked by Josh. "Tell me your idea" opens a new GitHub issue, agreed by Josh.
- The forge's cat is now the GitHub icon from NES.css, the one in the pickles.dev header. VT323 comes from Google Fonts, also like pickles.dev.
- Feedback still goes to the earliest page that owns it. Only update that page and the painted farm, not every page in between.
- Welcome and ending: three versions of each, drawn as frames 1 and 13 on the storyboard. Tapping a place is frame 2.

## The storyboard is one strip now (2026-12-29)
Josh asked for "an actual storyboard" in one wireframe style, so nobody has to wonder where new things go. Frames are numbered 1 to 13 in the order a visitor sees them. Show me around and Explain sit under "Maybe later", and dropped ideas are folded away at the bottom. `04-storyboard.html` is edited directly: `round2.py`, `round3.py`, `round4.py` and `ends.py` (painted mockups) are gone, and git has them.

## Josh's notes on the pull request (2026-12-29)
- "Fix the octocat though, probably make it black without an outline, and maybe give it some florescents at night?" It's a plain black cat now, with neon around it at night.
- "noticing some artifacts of the code jar after some of the steps thst doesnt do anythin". The jars stood outside between trips, for the rest of the story. Now they only show up while they're working: they fade in at their own door and fade out there. This replaces "waits on a pad" and "waits on its cart" on Motion.
