#!/usr/bin/env python3
"""Put story.json into farm.html and write ../09-farm.html.
Give it a file of pasted tweaks ("Farm changes: {...}") to save them into story.json first."""
import json,pathlib,sys
d=pathlib.Path(__file__).parent;story=json.loads((d/'story.json').read_text())
if len(sys.argv)>1:
    t=pathlib.Path(sys.argv[1]).read_text();by={b['id']:b for b in story};n=0
    for i,e in json.loads(t[t.index('{'):t.rindex('}')+1]).items():
        for f,v in e.items():
            o=by[i];*p,k=f.split('.')
            for q in p:o=o[q]
            o[k]=v;n+=1
    (d/'story.json').write_text(json.dumps(story,indent=1,ensure_ascii=False)+'\n');print(n,'changes saved')
(d.parent/'09-farm.html').write_text((d/'farm.html').read_text().replace('/*STORY*/',json.dumps(story,ensure_ascii=False).replace('<','\\u003c')))
# the cast page shares the farm's art
farm=(d/'farm.html').read_text();art=farm[farm.index('<script>\n{')+10:farm.index('function lot(')]
(d.parent/'10-cast.html').write_text((d/'cast.html').read_text().replace('/*ART*/',art).replace('/*CAST*/',(d/'cast.js').read_text()))
# day into night: the same art and cast, standing on the shared farm
cast=(d/'cast.js').read_text()
(d.parent/'07c-farm.html').write_text((d/'day.html').read_text().replace('/*ART*/',art[:art.index('const WIDE=')]).replace('/*PEOPLE*/',cast[:cast.index('const CAST=')]).replace('/*SCENE*/',(d/'scene.js').read_text()))
