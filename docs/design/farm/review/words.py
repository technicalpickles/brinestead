"""The farm's words that changed after Josh's comments on 2026-12-29. Layout and motion read them from here.
Merge into farm/story.json when the review reaches the painted farm."""
W={
'nov10':dict(what="Seven calls fail at Brent, my bot. almanac goes and looks, and opens one issue at the forge. (That's GitHub, for me.)"),
'nov11':dict(what="I ask Claude Code to work through the open issues. It finds the cause of this one by itself: the bot was copying a field from a tool's output back into its input.",
 why="Code can tell me that seven calls failed. Working out why takes some thinking, so that's where I use an agent."),
'nov12':dict(what="Claude wrote the fix in a session I was running. It's waiting at the forge, so I merge it and close the issue."),
'quiet':dict(what="Then it goes quiet. The issue sits there. So do a few things I'd started. farmhand is one of them, and it does nothing unless I'm there to approve it."),
'dec6':dict(what="I'm back, and I finish farmhand. Until now it did nothing unless I was there to approve its GitHub access. Now it has its own login, so it can work while I'm away.",
 why="My bursts just happen. I want work to keep going in between, so there's something ready to approve when one hits. Or I can do small bits here and there. mill does this kind of work too, but it wasn't ready for my setup yet."),
'dec7':dict(what="I'm not around. farmhand picks up the issue from Nov 21. It looks like the same failure, but this time the cause is different, and harmless. Its answer: nothing to build."),
'dec9':dict(what="farmhand's answer: it's harmless. One call failed, and Brent got past it by itself. There's nothing to fix, so I close the issue."),
'today':dict(what="mill and skift are here now, and farmhand is packing to move in with mill. The notes and one of those half-built things are still on my desk.",
 why="Those get done in my interactive sessions, when I'm around to steer."),
}
