"""Copy the agreed whys from the storyboard round into the story and the motion page."""
import json,pathlib
S=pathlib.Path(__file__).parent.parent
W={'nov11':("Nov 11","Code can tell me that seven calls failed. Working out why takes some thinking, so that's where I use a model."),
'nov12':("Nov 12","Claude can write the fix, but merged isn't the same as fixed. I want to see it working before I call it done. It's tedious, and I'd like to hand it off, but Claude needs better ways to check its own work first."),
'dec6':("Dec 6","My bursts just happen. I want work to keep going in between, so there's something ready to approve when one hits. Or I can do small bits here and there."),
'dec7':("Dec 7","almanac didn't call farmhand. It left an issue at the forge, and farmhand found it there. Neither one knows about the other, so I can swap one out without rebuilding the other."),
'dec9':("Dec 9","farmhand can say it's fine to close, but I'm still the one who closes it. Once I've watched it be right enough times, and checking has turned into a chore, I'll hand that off too.")}
if __name__=='__main__':
    p=S/'farm/story.json';st=json.loads(p.read_text());old={}
    for b in st:
        if b['id'] in W:old[b['id']]=b['why'];b['why']=W[b['id']][1]
    p.write_text(json.dumps(st,indent=1,ensure_ascii=False)+'\n')
    m=S/'06-motion.html';h=m.read_text()
    for k,(d,w) in W.items():
        i=h.index("{d:'%s'"%d);j=h.index(',y:"',i)+4;e=h.index('",m:',j)
        h=h[:j]+w+h[e:]
    m.write_text(h)
