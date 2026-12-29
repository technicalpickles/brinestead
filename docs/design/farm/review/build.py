#!/usr/bin/env python3
"""Write each stage's page with a review note on top: review/<n>.html.
The source pages stay as they are, so the notes never reach the real site.
Run farm/build.py first if the story or the cast changed."""
import pathlib,re,json
D=pathlib.Path(__file__).parent;S=D.parent
URL=json.loads((D/'urls.json').read_text())
# n, name, source, settled?, what to comment on, what changed since
P=[
(1,'Storyboard','04-storyboard.html',0,
 ["What happens, in what order, and whether any step is missing or not needed.",
  "Who it's for: a friend from Steading, watching alone, to see how you work and why. They should leave with an idea to steal or a suggestion for you.",
  "The parts that only exist here: the welcome page, Show me around, the Explain button, clicking a place, and the ending.",
  "New here: three real half-built things. They get their own card after Nov 12, and two are finished by today. farmhand is now told the same way everywhere, in the quiet and on Dec 6.",
  "Still undecided: which two questions the ending asks, and where \"Tell me your idea\" goes."],
 ["farmhand's \"moving to mill, still open\" sign became boxes by the door. Nothing on the painted farm says \"still open\" now.",
  "On Nov 11 you're out on your phone here. The story still has you in the house.",
  "The painted farm and the story still have one half-built thing with no name, and farmhand appears from nothing on Dec 6. They also still have you carrying the fix over on Nov 12."]),
(2,'Layout','05f-layout-round-2.html',0,
 ["Where each place sits, how big it is, and what's next to what.",
  "Whether you can tell what runs on your laptop, in your homelab, and outside.",
  "Whether it still works at phone size.",
  "New here: farmhand is half built on its lot until Dec 6, and there are two half-built things under your desk. On Dec 7, the issue farmhand is looking at lights up.",
  "Already agreed: the edges of the yards, and Explain's answers in the words."],
 ["The \"my laptop\" and \"my homelab\" names are gone from the painted farm. Only the flags say it now, even on a wide screen.",
  "The dotted yard edges became two rivers, with bridges.",
  "The half-built thing is under the desk here, like on the storyboard. On the painted farm it's out on the grass.",
  "The house is in the laptop's yard here. On the painted farm the rivers leave it between the two yards.",
  "On Nov 11 you're out on your phone here. The story still has you in the house.",
  "mill was a small box. Now it's the tallest building.",
  "There's a strip of sky across the top."]),
(3,'Motion','06-motion.html',0,
 ["How long each moment takes, and what happens before what.",
  "The three stops, and whether it's clear that it's waiting for you.",
  "The routes: who goes where, and which way.",
  "New here, from your comments: on Nov 10 the dashes run from almanac to Brent. On Nov 12 the fix is already at the forge. In the quiet farmhand keeps asking \"ok?\". On Dec 6 you build it, and on Dec 7 the issue lights up.",
  "Put the date in your comment, like \"Dec 7: too slow\"."],
 ["Same nine moments and three stops. Only Dec 6 got longer, 6.5 seconds instead of 4.5, to fit the building.",
  "The painted farm still has the hill, the long path, and you at home on Nov 11. It gets repainted when we reach it.",
  "\"found it\" and \"build nothing\" sat beside the helper here. In the story they sit on top of it, and on Dec 7 they cover its flag.",
  "Claude stops on the road outside the forge now. Here it goes to the door.",
  "The farm turns to night when you're away. Here only the house goes dark."]),
(4,'Three moods','07-moods.html',1,
 ["Only something from Lamplight, Sunset or Neon night that you want back."],
 ["You ruled out Lamplight, and asked for Sunset's colors with Neon night's glow. That's the next page."]),
(5,'Mood blends','07b-blends.html',1,
 ["Only something from Afterglow or Bright neon that you want back."],
 ["You picked Day into night. The story uses its colors exactly as they are here."]),
(6,'Day into night','07c-farm.html',0,
 ["Not ready yet. Do the Cast page first, then this gets repainted to match the layout.",
  "Colors, light, day and night, and how the buildings look.",
  "The rule \"lit means it's running\": is it clear, and does anything break it?",
  "Put the moment in your comment, like \"Nov 27: too dark\"."],
 ["The buildings and colors are the same in the story.",
  "The hill is still here. On the layout your house is now in the laptop's yard, on flat ground, with a hedge and trees as well as the river.",
  "\"Out, on my phone\" has the house dark here. It should stay lit, because your interactive sessions are running in it."]),
(7,'Cast','10-cast.html',0,
 ["How each character looks and moves. Tap the version you like, and use a comment when none of them is right.",
  "Six rows at the top need a pick: what Claude pulls you in, Claude on its own, plain code, almanac's building, your phone, and farmhand packing up.",
  "Picks don't reach Claude by themselves. Use \"Copy my picks\" at the bottom and paste them in chat."],
 ["The painted farm and the story. They still have the old carriage and almanac's old tower until you've picked."]),
(8,'Story','09-farm.html',0,
 ["The words, and who carries what.",
  "How it all feels together, once you've been through the earlier pages.",
  "Put the date in your comment, like \"Nov 21: wording\".",
  "Changes made in \"Tweak this moment\" don't reach Claude by themselves. Copy them from the panel and paste them in chat."],
 ["\"Today\" says the half-built thing is on your desk, but it's drawn outside the house.",
  "On Dec 7, \"build nothing\" covers the helper's flag."]),
]
# kind of feedback -> the earliest page that owns it
ROUTE=[("What happens, the order, the intro or the ending",1),("Where things sit, or their size",2),("Timing, stops or routes",3),("Colors, light or buildings",6),("How a character looks or moves",7),("The words, or who carries what",8)]
NAME={p[0]:p[1] for p in P}
link=lambda n,t=None:f'<a href="{URL[str(n)]}">{t or f"{n}. {NAME[n]}"}</a>' if str(n) in URL else (t or f"{n}. {NAME[n]}")
CSS='''<style>
#rv{all:initial;display:block;box-sizing:border-box;max-width:1080px;margin:12px auto 20px;padding:14px 16px;background:#fff3b8;color:#2b2438;font:16px/1.45 system-ui,sans-serif;border-radius:4px}
#rv *{all:revert;box-sizing:border-box;font-family:inherit;color:inherit}
#rv h2{font:700 19px/1.25 system-ui,sans-serif;margin:0 0 8px}#rv h3{font:700 16px/1.3 system-ui,sans-serif;margin:12px 0 2px}
#rv ul{margin:0;padding-left:20px}#rv li{margin:3px 0}#rv p{margin:0 0 6px;max-width:none}
#rv a{color:#4a2a9c;text-decoration:underline}#rv summary{font-weight:700;cursor:pointer;padding:10px 0}#rv details{margin-top:4px}
#rv nav{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 16px;border-top:1px solid #cdbb68;margin-top:8px;padding-top:4px}#rv nav a{padding:10px 0}#rv a:focus-visible,#rv summary:focus-visible{outline:3px solid #4a2a9c;outline-offset:2px}
</style>'''
def note(n,name,_,done,focus,since):
    ul=lambda a:'<ul>'+''.join(f'<li>{x}</li>' for x in a)+'</ul>'
    o=f'<aside id="rv" aria-label="Review note"><h2>Review {n} of {len(P)}: {name}</h2>'
    if done:o+=f'<p><b>Already decided, so you can skip this one.</b> Comment on colors in {link(6)}.</p>'
    o+='<h3>Comment here on</h3>'+ul(focus)
    o+='<h3>Comment elsewhere on</h3>'+ul(f'{k}: {link(m)}' for k,m in ROUTE if m!=n)
    o+=f'<details{" open" if n in(2,3,8) else ""}><summary>{"What doesn’t match yet" if n==8 else "What changed after this page"}</summary>'+ul(since)+'</details><nav>'
    o+=(link(n-1,f'← {n-1}. {NAME[n-1]}') if n>1 else '<span></span>')+(link(n+1,f'{n+1}. {NAME[n+1]} →') if n<len(P) else '')
    return o+'</nav></aside>'
META={1:('Farm storyboard','A stick-figure storyboard of a farm story about one software bug, from a welcome page through nine dated scenes to an ending. A yellow note on top says what to review here and what to review on the later pages.'),
      2:('Farm layout','Grey-box layouts of a small farm where each building is part of a software setup, shown at four moments in wide and phone sizes. A yellow note on top says what to review here and what to review on the later pages.')}
def swap(h,a,b,least=1):
    assert h.count(a)>=least,a
    return h.replace(a,b)
for p in P:
    n=p[0];h=(S/p[2]).read_text()
    if n in META:
        t,m=META[n];h=re.sub(r'<title>.*?</title>',f'<title>{t}</title>\n<meta name="claude:search" content="{m}">',h,count=1);h=swap(h,'background:#fff;margin:0 auto','background:#fff;color-scheme:light;margin:0 auto')
    h=h.replace('</head>',CSS+'</head>',1);h=re.sub(r'<body>',lambda _:'<body>'+note(*p),h,count=1)
    (D/f'{n}.html').write_text(h)
print('wrote',len(P))
