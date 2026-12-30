#!/usr/bin/env python3
"""Build the review pages from the farm in site/farm: ../09-farm.html, 10-cast.html and 07c-farm.html.
site/farm.go builds the real one, without the tweak panel.
Give it a file of pasted tweaks ("Farm changes: {...}") to save them into story.json first."""
import json,pathlib,sys
d=pathlib.Path(__file__).resolve().parent;src=d.parents[3]/'site/farm';story=json.loads((src/'story.json').read_text())
if len(sys.argv)>1:
    t=pathlib.Path(sys.argv[1]).read_text();by={b['id']:b for b in story};n=0
    for i,e in json.loads(t[t.index('{'):t.rindex('}')+1]).items():
        for f,v in e.items():
            o=by[i];*p,k=f.split('.')
            for q in p:o=o[q]
            o[k]=v;n+=1
    (src/'story.json').write_text(json.dumps(story,indent=1,ensure_ascii=False)+'\n');print(n,'changes saved')
farm=(src/'farm.html').read_text();art=farm[farm.index('<script>\n{')+10:farm.index('/*PEOPLE*/')]
cast=(src/'cast.js').read_text();people=cast[:cast.index('const CAST=')]
fill=lambda h:h.replace('/*ART*/',art).replace('/*PEOPLE*/',people).replace('/*SCENE*/',(src/'scene.js').read_text())
# the story, the cast and day into night all share one set of drawings
FONT='<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=VT323&display=swap">'
(d.parent/'09-farm.html').write_text(fill(farm).replace('<!--FONT-->',FONT).replace('name="description"','name="claude:search"').replace('/*HOME*/','https://technicalpickles.com/brinestead/').replace('/*STORY*/',json.dumps(story,ensure_ascii=False).replace('<','\\u003c')))
(d.parent/'10-cast.html').write_text(fill((d/'cast.html').read_text()).replace('/*CAST*/',cast))
(d.parent/'07c-farm.html').write_text(fill((d/'day.html').read_text()))
