import pathlib
S=pathlib.Path(__file__).parent.parent;h=(S/'04-storyboard-round-1.html').read_text()
def sw(a,b,n=None):
    global h
    assert h.count(a)>=1 and (n is None or h.count(a)==n),(h.count(a),a)
    h=h.replace(a,b)
# the forge, not the board
for a,b in[("'issue board'","'the forge'"),("T(211,138,'board','s')","T(211,138,'forge','s')"),('one issue to the board','one issue to the forge'),('code, the board, a model','code, the forge, a model'),('almanac, the issue board, farmhand','almanac, the forge, farmhand'),('still on the board','still at the forge')]:sw(a,b)
# comment: better stick figures. Same shapes as the farm's own cast.
i=h.index('const josh=');j=h.index('const house=')
h=h[:i]+r'''const fill=(x,y,w,k,r=0)=>`<rect x="${x}" y="${y}" width="${w}" height="${k}" rx="${r}" fill="#222"/>`;
// Josh: short hair, glasses, beard
const josh=(x,y)=>body(x,y)+`<circle cx="${x}" cy="${y}" r="11" fill="#fff" stroke="#222" stroke-width="2"/><path d="M${x-10.5} ${y+3}A11 11 0 0 0 ${x+10.5} ${y+3}Q${x+5} ${y+6} ${x} ${y+5}Q${x-5} ${y+6} ${x-10.5} ${y+3}Z" fill="#222"/><path d="M${x-9} ${y-6.5}A11 11 0 0 1 ${x+9} ${y-6.5}Q${x} ${y-9} ${x-9} ${y-6.5}Z" fill="#222"/>`+`<rect x="${x-8}" y="${y-4}" width="6.5" height="5" fill="#fff" stroke="#222" stroke-width="1.4"/><rect x="${x+1.5}" y="${y-4}" width="6.5" height="5" fill="#fff" stroke="#222" stroke-width="1.4"/>`+`<path d="M${x-1.5} ${y-2}H${x+1.5}" stroke="#222" stroke-width="1.4"/>`;
// Claude: wide body, stubby arms, four legs. Feet land at y+52, like everyone's.
const model=(x,y)=>[-12,-6,4,10].map(d=>fill(x+d,y+43,3,9)).join('')+fill(x-23,y+29,46,7)+`<rect x="${x-17}" y="${y+20}" width="34" height="24" fill="#fff" stroke="#222" stroke-width="2"/>`+fill(x-9,y+26,3,7)+fill(x+6,y+26,3,7);
// plain code: a pickle jar on two legs
const cart=(x,y)=>fill(x-7,y+11,3,6)+fill(x+4,y+11,3,6)+`<rect x="${x-10}" y="${y-9}" width="20" height="21" rx="4" fill="#fff" stroke="#222" stroke-width="2"/>`+fill(x-11,y-13,22,5,1)+`<rect x="${x-5}" y="${y-5}" width="10" height="14" rx="5" fill="#bbb"/>`+fill(x-3,y-1,1.8,3)+fill(x+1.4,y-1,1.8,3);
'''+h[j:]
sw("T(152,40,'a model','','start')","T(158,40,'Claude','','start')")
# key: two halves that wrap on a phone
sw('<svg viewBox="0 0 760 74" style="border:0;max-width:760px" id="key"></svg>','<div class="key"><svg viewBox="0 0 368 74" id="key"></svg><svg viewBox="368 0 368 74" id="key2"></svg></div>')
sw("document.getElementById('key').innerHTML=","document.getElementById('key2').innerHTML=document.getElementById('key').innerHTML=")
# comment: separate each step from the next. One card each, name on top.
sw('minmax(300px,1fr));gap:18px','minmax(min(100%,300px),1fr));gap:22px')
sw('figure{margin:0}','figure{margin:0;padding:12px;background:#ece8f6;border-radius:8px} figure>b{display:block;font-size:17px;line-height:1.25;margin-bottom:8px} .key{display:flex;flex-wrap:wrap;margin-bottom:8px} .key svg{border:0;flex:0 1 368px;width:auto} .short{background:#ece8f6;border-radius:8px;padding:14px 16px;margin:12px 0 16px} .short h2{margin:0 0 6px} .short p{font-size:17px} .short ul{margin:0;padding-left:20px} figcaption b.draft{display:inline;background:#fff3b8;padding:0 5px;border-radius:3px;font-weight:600}')
sw('.why:before{content:"Why: ";font-weight:600}','.why i{font-style:normal;font-weight:600}')
sw('`<figure><svg viewBox="0 0 360 230">${a}</svg><figcaption><b>${t}</b>${c}','`<figure><b>${t}</b><svg viewBox="0 0 360 230">${a}</svg><figcaption>${c}')
sw('<span class="why">${w}</span>','<span class="why"><i>Why:</i> ${w}</span>')
# comment: explain the story early, at a glance
sw('<h1>Storyboard: the bug that came back</h1>','''<h1>Storyboard: the bug that came back</h1>
<section class="short"><h2>The story in short</h2>
<p>My bot starts failing, and something notices before I do. Claude finds the cause and I ship the fix. Nine days later it looks like the bug is back, right as I go quiet for two weeks.</p>
<p>When I'm back, I build a helper that can look into things while I'm away. It looks, and the new failure turns out to be harmless. It says to build nothing, and I close the issue.</p>
<ul><li><b>Brent</b> is my bot, the one that fails.</li><li><b>almanac</b> notices and writes it down. It's plain code.</li><li><b>the forge</b> is GitHub, where the issue sits.</li><li><b>farmhand</b> is the helper I build. It's Claude on a timer.</li></ul></section>''')
sw('Stick figures on purpose.','Rough drawings on purpose.')
# comment: things break
sw('''T(62,68,'things break and','s')+T(62,83,"I don't find out",'s')''','''T(62,58,"things break, and it's",'s')+T(62,73,"a while before I find",'s')+T(62,88,"out or fix it",'s')''')
# comments on the whys: drafts until Josh says yes
for a,b in[
 ('"Judgment is the part worth a model."',"Code can tell me that seven calls failed. Working out why takes some thinking, so that's where I use a model."),
 ('"I decide what merges and what\'s done."',"Claude can write the fix, but merged isn't the same as fixed. I want to see it working before I call it done. It's tedious, and I'd like to hand it off, but Claude needs better ways to check its own work first."),
 ('"I don\'t need to do more in the bursts. I need work to keep going between them."',"My bursts just happen. I want work to keep going in between, so there's something ready to approve when one hits. Or I can do small bits here and there."),
 ('"almanac didn\'t call farmhand. They only meet at the board."',"almanac didn't call farmhand. It left an issue at the forge, and farmhand found it there. Neither one knows about the other, so I can swap one out without rebuilding the other."),
 ('"A model\'s opinion never closes anything."',"farmhand can say it's fine to close, but I'm still the one who closes it. Once I've watched it be right enough times, and checking has turned into a chore, I'll hand that off too."),
]:
    sw(a,'`'+b+'`',1)
(S/'04-storyboard.html').write_text(h)
