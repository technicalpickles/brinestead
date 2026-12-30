"""Layout round 2: 05e plus what the storyboard settled. Writes 05f-layout-round-2.html. Words come from farm/story.json."""
import json,pathlib,re
S=pathlib.Path(__file__).parent.parent
h=(S/'05e-layout-final.html').read_text();sb=(S/'04-storyboard.html').read_text()
def sw(a,b):
    global h
    assert h.count(a)==1,(h.count(a),a);h=h.replace(a,b)
st={b['id']:b for b in json.loads((S.parents[2]/'site/farm/story.json').read_text())}
import sys;sys.path.insert(0,str(S/'review'))
from words import W
for k,v in W.items():st[k].update(v)
words={k:[d,st[i]['what'],st[i]['why']] for k,d,i in[('out','Nov 11','nov11'),('burst','Nov 12','nov12'),('quiet','Nov 27','quiet'),('solo','Dec 7','dec7'),('today','Today','today')]}
# the storyboard's own figures, so both pages match
fig=sb[sb.index('const fill='):sb.index('// plain code')]
body=re.search(r'const L=.*',sb).group(0)+'\n'+re.search(r'const body=.*',sb).group(0)
sw('''h2{font-size:18px;margin:24px 0 0} p{margin:0 0 8px}''','''h2{font-size:19px;margin:26px 0 4px} p{margin:0 0 8px;max-width:75ch}
.short{background:#ece8f6;border-radius:8px;padding:14px 16px;margin:12px 0 16px} .short h2{margin:0 0 6px} .short p{font-size:17px;margin:0}
.card{background:#ece8f6;border-radius:8px;padding:12px;box-sizing:border-box} .card>b{display:block;font-size:17px;line-height:1.25} .card>span{display:block;margin:2px 0 8px}
.screen{border:2px solid #222;background:#fff;font-size:15px} .top{display:flex;justify-content:space-between;align-items:center;padding:7px 10px;font-weight:600} .pill{border:1.5px solid #222;border-radius:14px;padding:3px 11px;font-weight:400}
.words{border-top:2px solid #222;padding:9px 12px} .words b{display:block;font-size:17px} .words i{display:block;margin-top:4px} .btn{display:flex;gap:8px;padding:0 10px 10px} .btn span{border:1.5px solid #222;border-radius:5px;padding:8px 4px;text-align:center;flex:1} .btn{align-items:stretch} .btn span:nth-child(2){flex:1.6;display:grid;place-items:center;background:#222;color:#fff}
.key{display:flex;flex-wrap:wrap;gap:6px 22px;margin:0 0 6px} .key span{display:flex;align-items:center;gap:7px} .key svg{width:34px;height:40px}''')
sw('.row{display:flex;flex-wrap:wrap;gap:16px;margin-bottom:16px} .w{flex:0 0 560px;max-width:100%} .p{flex:0 0 209px}','.row{display:flex;flex-wrap:wrap;align-items:flex-start;gap:22px;margin:10px 0 16px} .w{flex:0 0 555px;max-width:100%} .p{flex:0 1 351px}')
sw('<h1>The layout: yards with flags</h1>','''<h1>The layout: yards with flags</h1>
<section class="short"><h2>What you're looking at</h2><p>One screen of the farm, at five moments from the storyboard. My laptop is a whole yard, on the left and across the front. almanac, mill and farmhand run there by themselves. My house on the hill is there too, and it's where my interactive sessions run. It's lit while I'm working, even from my phone. My homelab's yard is on the right, and the forge is in the middle, where everyone meets.</p></section>''')
sw(" farmhand's helper carries its yard's flag when it leaves. On a phone, the flag replaces the yard's name. Dashed: not there yet. Boxes only."," Claude carries the laptop flag when it leaves farmhand. On a phone, the flag replaces the yard's name. Boxes only.")
sw('<div id="out"></div>','<div class="key" id="key"></div><div id="out"></div>')
sw('const ST=',body+'\n'+fig+'''const at=(x,y,z,f)=>`<g transform="translate(${x} ${y}) scale(${z})">${f(0,0)}</g>`;
const iss=(x,y,c)=>R(x,y,8,10)+(c=='!'?T(x+4,y+8,'!',8,'font-weight:700'):`<path d="M${x+2} ${y+5.5}L${x+3.6} ${y+7.4}L${x+6.2} ${y+3}" fill="none" stroke="#222" stroke-width="1.2"/>`);
const WORDS='''+json.dumps(words,ensure_ascii=False).replace('<','\\u003c')+''';
const ST=''')
# every place has a road from the first day, used or not (Josh, 2026-12-29). Brent's joins skift's, on the homelab side.
sw("if(!off[n])o+=road(P[n],P.board,ph?3:5)","o+=n=='Brent'?`<path d=\"${P.lane}\" fill=\"none\" stroke=\"#cfcfcf\" stroke-width=\"${ph?3:5}\"/>`:road(P[n],P.board,ph?3:5)")
sw("ph?'board':'issue board',ph?8.5:9.5)+T(P.board[0]+P.board[2]/2,P.board[1]+P.board[3]-6,st.b,11,'font-weight:700')","ph?'forge':'the forge',ph?8.5:9.5)+st.b.split(' ').map((c,i,a)=>iss(P.board[0]+P.board[2]/2-a.length*5+1+i*10,P.board[1]+P.board[3]-(ph?23:18),c)).join('')")
# in the house: a desk with the notes on it and the half-built thing under it, then Josh
sw("T(x+w/2,y+10,st.in?'home, lights on':'home, dark',Math.min(9.5,w/8.2)","T(x+w/2,y+(ph?7.5:10),st.in?'home, lights on':'home, dark',ph?7:9.5")
i=h.index("+R(x+w*.1,y+h*.5,w*.42");j=h.index(" if(st.walk)")
h=h[:i]+'''+R(x+w*.12,y+h*.52,w*.44,3,'#6f6f6f')+R(x+w*.14,y+h*.52+3,2,h*.4-3,'#6f6f6f')+R(x+w*.54-2,y+h*.52+3,2,h*.4-3,'#6f6f6f')+[...Array(st.n).keys()].map(i=>R(x+w*.12+(ph?4:9)+(i%4)*(ph?6.5:7),y+h*.52-(ph?4.6:6)-(i>3?(ph?4.8:6):0),ph?4:5,ph?4:5)).join('')+R(x+w*.34-6,y+h*.92-10,12,10,'#fff','stroke-dasharray="2 1.5"')+R(x+w*.34-6,y+h*.92-4,12,4,'#bbb')+(st.in?at(x+w*.78,y+h*.94-52*(ph?.4:.52),ph?.4:.52,josh):'');
'''+h[j:]
sw('''o+=`<circle cx="${a}" cy="${c}" r="${ph?4:5}" fill="#111"/>`+flag(a+(ph?2:3),c-(ph?15:19),'L',ph?.7:.85)''','''const z=ph?.3:.42;o+=at(a,c+5-52*z,z,model)+flag(a+(ph?4:7),c-(ph?16:20),'L',ph?.7:.85)''')
i=h.index(" o+=R(5,H,W-10");j=h.index("const home={home:");h=h[:i]+''' return `<svg viewBox="0 0 ${W} ${H-(ph?0:0)}">${o}</svg>`}
'''+h[j:]
i=h.index("const K=Object.keys(ST)")
h=h[:i]+r'''const TT={burst:['Nov 12: I close it',"I'm home, with the lights on. This one has the most words of any moment."],quiet:['Nov 27: quiet',"I'm away, so the house is dark. The bug came back, and nobody's on it."],solo:['Dec 7: farmhand goes by itself',"Still away. Claude walks from farmhand to the forge."],today:['Today','mill and skift are here, and farmhand has boxes by the door.']};
const screen=(P,ph,k,ask)=>{const[d,c,y]=WORDS[k];return`<div class="screen"><div class="top"><span>One real bug</span><span class="pill">? Explain</span></div>${scene(P,ph,k)}<div class="words">${ask||`<b>${d}</b>${c}<i>Why: ${y}</i>`}</div><div class="btn">${ask?'<span>☑ Keep explaining</span><span>▶ Keep going</span>':`<span>Back</span><span>${k=='burst'?'Pause':k=='today'?'Watch again':'Next turn ▶'}</span><span>Next</span>`}</div></div>`};
const card=(ph,k,t,s,ask)=>`<div class="card ${ph?'p':'w'}"><b>${t}</b><span>${s}</span>${screen(ph?P1:W1,ph,k,ask)}</div>`;
const K=Object.keys(ST),E="<b>What's happening</b>farmhand found the issue at the forge and sent Claude to look into it. I'm not involved yet.",F="<b>farmhand</b>Investigates reports while I'm away. It's Claude on a timer.<i>Moving to mill. Still open today.</i>";
const ks=(b,s)=>`<span><svg viewBox="0 0 34 40">${b}</svg>${s}</span>`;
document.getElementById('key').innerHTML=ks(at(17,8,.58,josh),'me')+ks(at(17,4,.62,model),'Claude')+ks(iss(13,15,'!'),'open issue')+ks(iss(13,15,'✓'),'closed issue')+ks(R(13,17,7,7),'sticky note')+ks(R(9,12,16,14,'#fff','stroke-dasharray="2 1.5"')+R(9,21,16,5,'#bbb'),'half-built thing')+ks(R(3,12,28,16,'#fff','stroke-dasharray="3 2"'),'not there yet');
document.getElementById('out').innerHTML='<h2>Wide screen</h2><div class="row">'+K.map(k=>card(0,k,...TT[k])).join('')+'</div><h2>Phone</h2><p>About life size, if you\'re on a phone.</p><div class="row">'+K.map(k=>card(1,k,...TT[k])).join('')+'</div><h2>Asking for help</h2><p>The storyboard has an Explain button and places you can click, and this page had no spot for either. Claude\'s suggestion: Explain sits above the farm, and answers show up where the words go, so nothing ever covers the farm.</p><div class="row">'+card(1,'solo','Press Explain',"What's happening right now?",E)+card(1,'today','Click a place','What is this thing? Here, farmhand.',F)+'</div>';
</script></body></html>
'''
sw("const ST={burst:","const ST={out:{t:'Nov 11',in:1,n:2,b:'!',out:1},burst:")
# out: Claude is at my place in the lit house, and I'm on the hill with my phone
sw("(st.in?at(x+w*.78,y+h*.94-52*(ph?.4:.52),ph?.4:.52,josh):'')","(st.out?at(x+w*.78,y+h*.94-52*(ph?.42:.55),ph?.42:.55,model)+(ph?at(27,144-52*.36,.36,josh)+R(32,133,3,4.5):at(56,158-52*.55,.55,josh)+R(63,141,4.5,7)):st.in?at(x+w*.78,y+h*.94-52*(ph?.4:.52),ph?.4:.52,josh):'')")
sw("const TT={","const TT={out:['Nov 11: out, on my phone',\"I'm on the hill with my phone, and still working. The house stays lit, because my interactive sessions are running in there.\"],")
sw("k=='burst'?'Pause'","k=='burst'||k=='out'?'Pause'")
# the house is my laptop, so the laptop's yard wraps around the front to include it
sw("zone(P.lz,ph?'':'my laptop','#f0f0f0')","`<path d=\"${P.yard}\" fill=\"#f0f0f0\" stroke=\"#777\" stroke-dasharray=\"2 3\" stroke-linejoin=\"round\"/>`+T(P.lz[0]+P.lz[2]/2,P.lz[1]+8.5,ph?'':'my laptop',8,'font-weight:700')")
sw("lz:[5,5,102,86],hz:[193,5,102,78]","yard:'M5 5H107V80H295V168H5Z',lz:[5,5,102,86],hz:[193,5,102,70]")
sw("lz:[4,4,35,78]","yard:'M4 4H39V74H108V144H4Z',lz:[4,4,35,78]")
# what marks the edges: a few natural boundaries, same scene
sw("if(mode=='yards')o+=","if(P.edge)o+=edges(P,ph)+T(P.lz[0]+P.lz[2]/2,P.lz[1]+8.5,ph?'':'my laptop',8,'font-weight:700')+T(P.hz[0]+P.hz[2]/2,P.hz[1]+8.5,ph?'':'my homelab',8,'font-weight:700')+P.flags.map(f=>flag(...f)).join('');else if(mode=='yards')o+=")
sw("function scene(P,ph,k)",r"""const edges=(P,ph)=>{const e=P.edge,lx=ph?39:107,hx=ph?74:193,fy=ph?74:79,rt=ph?111:299,bt=ph?145:169,z=ph?.62:1;
 // where paths cross an edge: [x, y, which edge, going sideways or up]
 const X=ph?[[39,45,'l'],[39,64,'l'],[57,74,'f'],[74,46,'h']]:[[107,49,'l'],[107,59,'l'],[164,79,'f'],[193,53,'h']];
 const runs={l:[[lx,2],[lx,fy]],f:[[lx,fy],[rt,fy]],h:[[hx,2],[hx,fy]]};
 const pts=(k,step)=>{const[[a,b],[c,d]]=runs[k],n=Math.round(Math.hypot(c-a,d-b)/step);return[...Array(n+1).keys()].map(i=>[a+(c-a)*i/n,b+(d-b)*i/n]).filter(([x,y])=>!X.some(q=>q[2]==k&&Math.hypot(q[0]-x,q[1]-y)<(ph?4:6)))};
 const ground=(l,h,o)=>`<path d="M1 1H${rt}V${bt}H1Z" fill="${o}"/><path d="M1 1H${lx}V${fy}H${rt}V${bt}H1Z" fill="${l}"/><path d="M${hx} 1H${rt}V${fy}H${hx}Z" fill="${h}"/>`;
 const river=k=>{const[[a,b],[c,d]]=runs[k],w=ph?2:4,m=[(a+c)/2,(b+d)/2],v=a==c;return`<path d="M${a} ${b}Q${v?a+w:(a+m[0])/2} ${v?(b+m[1])/2:b+w*.6} ${m[0]} ${m[1]}T${c} ${d}" fill="none" stroke="#7fb2de" stroke-width="${ph?4:7}" stroke-linecap="round"/>`+X.filter(q=>q[2]==k).map(q=>v?R(q[0]-6*z,q[1]-3.5*z,12*z,7*z,'#c79a66'):R(q[0]-4*z,q[1]-6*z,8*z,12*z,'#c79a66')).join('')};
 const hedge=k=>pts(k,ph?3.2:5).map(([x,y],i)=>`<circle cx="${x}" cy="${y}" r="${(ph?2.1:3.4)+(i%3)*.3}" fill="#6fa565" stroke="#3f6b3a" stroke-width=".7"/>`).join('');
 const wood=k=>pts(k,ph?5:8).map(([x,y],i)=>{const q=(ph?.62:1)*(1+(i%3)*.12),t=i%2*2*z;return`<path d="M${x+t} ${y-8*q}L${x+t+4.4*q} ${y+3*q}H${x+t-4.4*q}Z" fill="#4f8a5b" stroke="#2f5a3a" stroke-width=".8"/><path d="M${x+t} ${y+3*q}v${2.6*q}" stroke="#6b4a2c" stroke-width="1.6"/>`}).join('');
 const ledge=k=>{const[[a,b],[c,d]]=runs[k],v=a==c,w=ph?3.5:6;return R(v?a-w/2:a-w/2,v?b:b-w/2,v?w:c-a+w/2,v?d-b:w,'#b9a58c')+pts(k,ph?4:7).map(([x,y])=>`<path d="${v?`M${x-w/2} ${y}h${w}`:`M${x} ${y-w/2}v${w}`}" stroke="#7d6a52" stroke-width=".8"/>`).join('')+X.filter(q=>q[2]==k).map(q=>[0,1,2].map(i=>v?R(q[0]-w/2+i*w/3,q[1]-3.5*z,w/3,7*z,['#efe6d8','#ddd0bc','#cbbb a3'.replace(' ','')][i]):R(q[0]-4*z,q[1]-w/2+i*w/3,8*z,w/3,['#cbbba3','#ddd0bc','#efe6d8'][i])).join('')).join('')};
 const all=f=>['l','f','h'].map(f).join('');
 if(e=='river')return ground('#edf3e6','#edf3e6','#edf3e6')+all(river);
 if(e=='hedge')return ground('#edf3e6','#edf3e6','#edf3e6')+all(hedge);
 if(e=='wood')return ground('#edf3e6','#edf3e6','#edf3e6')+all(wood);
 if(e=='ledge')return ground('#dfead3','#f4f1ea','#f4f1ea')+river('h')+ledge('l')+ledge('f');
 if(e=='ground')return ground('#d5e6c4','#d9d9e6','#f3e6c8');
 return ground('#e3eed8','#e6e6ef','#f6efdf')+river('h')+hedge('l')+hedge('f')};
function scene(P,ph,k)""")
sw("""document.getElementById('out').innerHTML='""","""const ED=[['river','1. Rivers','What the painted farm has. It would need a new stretch along the front, between my house and the forge.','Good: bridges show where things cross. Cost: three rivers is a lot of water, mostly around the forge.'],['hedge','2. Hedges','Gaps where the paths go through.','Good: looks like a yard someone planted, and takes little room. Cost: easy to miss.'],['wood','3. A line of trees','Paths go between the trees.','Good: cozy, and easy to see. Cost: tall, so on a phone it crowds the buildings.'],['ledge','4. Higher ground','My laptop sits up on a stone ledge, with steps down. The hill is part of it.','Good: makes sense of the hill, and going down to the forge means something. Cost: the hardest to paint.'],['ground','5. Different ground','Grass, stone and a dirt square. No line at all.','Good: calmest, and works at any size. Cost: at night, the colors get close to each other.'],['mix','6. A hedge and a river',"A hedge around my laptop. The homelab is across the river, with its own ground.",'Good: each edge means something. The hedge is my own yard, and the water is another machine. Cost: two things to paint.']];
const pair=([e,t,d,g])=>`<div class="card w"><b>${t}</b><span>${d}</span><div style="display:flex;flex-wrap:wrap;gap:8px;align-items:flex-start"><div class="screen" style="flex:1 1 300px">${scene({...W1,edge:e},0,'today')}</div><div class="screen" style="flex:.4 1 142px">${scene({...P1,edge:e},1,'today')}</div></div><span style="margin:8px 0 0">${g}</span></div>`;
document.getElementById('out').innerHTML='<h2>What marks the edges?</h2><p>Six ways to show where one yard ends and the next starts, wide and phone. The colors are only there to tell things apart. Claude would pick 6.</p><div class="row">'+ED.map(pair).join('')+'</div>'+'""")
# Josh: use a combination. Each kind of edge gets one job; ground has a color and a texture. Day and night.
sw(" if(e=='ground')return",r""" if(e=='all'){
  const n=P.night,c=n?{g:'#33456b',t:'#4c6590',d:'#5a4a6e',e:'#77628a',s:'#474a78',q:'#6165a0',w:'#58b7d8',b:'#a98a78',h:'#1f3a4c',o:'#5f93a0',f:'#1b3344'}:{g:'#d3e6c0',t:'#9cc184',d:'#f0dfc0',e:'#d3b98c',s:'#dcdce8',q:'#b4b4cc',w:'#7fb2de',b:'#c79a66',h:'#6fa565',o:'#3f6b3a',f:'#4f8a5b'};
  const id=(n?'n':'d')+(ph?'p':'w'),u=ph?.62:1;
  const pat=(k,w,h,bg,fg,d)=>`<pattern id="${k}${id}" width="${w}" height="${h}" patternUnits="userSpaceOnUse" patternTransform="scale(${u})"><rect width="${w}" height="${h}" fill="${bg}"/><path d="${d}" fill="none" stroke="${fg}" stroke-width=".9"/></pattern>`;
  const defs='<defs>'+pat('g',18,14,c.g,c.t,'M3 6l1.5-3l1.5 3M12 12l1.5-3l1.5 3')+pat('d',14,12,c.d,c.e,'M3 3h1.6M10 5h1.2M6 9.5h1.6M12.5 11h1')+pat('s',16,12,c.s,c.q,'M0 .5H16M0 6.5H16M5 .5V6.5M13 6.5V12')+'</defs>';
  const water=`M${hx} -3Q${hx+4*u} ${fy*.3} ${hx} ${fy*.55}T${hx+7*u} ${fy-1}Q${(hx+rt)/2} ${fy+4*u} ${rt+3} ${fy}`;
  const bush=(x,y,i)=>`<circle cx="${x}" cy="${y}" r="${(ph?2.1:3.4)+(i%3)*.3}" fill="${c.h}" stroke="${c.o}" stroke-width=".8"/>`;
  const tree=([x,y,z])=>`<path d="M${x} ${y-13*z}L${x+7*z} ${y}H${x-7*z}Z" fill="${c.f}" stroke="${c.o}" stroke-width=".8"/><path d="M${x} ${y}v${4*z}" stroke="${c.b}" stroke-width="1.8"/>`;
  const trees=ph?[[6,92,.6],[12,97,.55],[5,104,.65],[11,111,.6],[104,92,.6],[99,97,.5],[106,103,.65],[102,110,.6]]:[[13,98,1],[27,103,.9],[10,117,1.1],[28,123,1],[15,137,1.1],[288,100,1],[273,104,.9],[291,119,1.1],[275,125,1],[287,139,1.1]];
  return defs+ground(`url(#g${id})`,`url(#s${id})`,`url(#d${id})`)+`<path d="${water}" fill="none" stroke="${c.w}" stroke-width="${ph?4.5:8}" stroke-linecap="round"/>`+X.filter(q=>q[2]=='h').map(q=>R(q[0]-7*u,q[1]-4*u,14*u,8*u,c.b)).join('')+pts('l',ph?3.2:5).map(([x,y],i)=>bush(x,y,i)).join('')+pts('f',ph?3.2:5).filter(q=>q[0]<hx-1).map(([x,y],i)=>bush(x,y,i)).join('')+trees.map(tree).join('')}
 if(e=='ground')return""")
sw("const ED=[[",r"""const mixed=(P,ph,n)=>{let v=scene({...P,edge:'all',night:n},ph,'today').replaceAll('#ececec',n?'#40567f':'#e2efd2').replaceAll('#cfcfcf',n?'#8d7f96':'#d8c7a4');return n?v.replaceAll('#e2e2e2','#a9a6c4').replace('font-weight:700">my laptop','font-weight:700;fill:#fff">my laptop').replace('font-weight:700">my homelab','font-weight:700;fill:#fff">my homelab'):v};
const both=(t,d,n)=>`<div class="card w"><b>${t}</b><span>${d}</span><div style="display:flex;flex-wrap:wrap;gap:8px;align-items:flex-start"><div class="screen" style="flex:1 1 300px">${mixed(W1,0,n)}</div><div class="screen" style="flex:.4 1 142px">${mixed(P1,1,n)}</div></div></div>`;
const ED=[[""")
sw("<h2>What marks the edges?</h2><p>Six ways to show where one yard ends and the next starts, wide and phone. The colors are only there to tell things apart. Claude would pick 6.</p>","<h2>The edges, together</h2><p>Each one has its own job. A hedge goes around my own yard. The river means another machine. Trees are the edge of the farm. The ground says whose yard it is: grass for my laptop, dirt at the forge, stone for the homelab.</p><div class=\"row\">'+both('Day','Rough colors, to check that everything reads.',0)+both('Night','The same farm after dark.',1)+'</div><h2>One at a time</h2><p>The six I started from.</p>")
# Josh: no hill. The house is just a place in the laptop's yard, with a short path to the forge.
import re
def rx(p,r,n):
    global h
    h,c=re.subn(p,r,h);assert c==n,(c,p)
sw('<path d="${P.hill}" fill="#ececec" stroke="#222" stroke-width="1.3"/>','')
rx(r"hill:'[^']*',",'',2)
sw("trail:'M206 130C238 124 206 98 176 84C158 78 147 76 146 70'","trail:'M148 90V68'")
sw("trail:'M94 118C104 104 74 92 57 74'","trail:'M57 88V64'")
sw("[164,79,'f']","[148,79,'f']")
sw(".replaceAll('#ececec',n?'#40567f':'#e2efd2')","")
sw("I'm on the hill with my phone","I'm out in the yard with my phone")
sw("My house on the hill is there too","My house is there too")
sw("'4. Higher ground','My laptop sits up on a stone ledge, with steps down. The hill is part of it.','Good: makes sense of the hill, and going down to the forge means something.","'4. Higher ground','My laptop sits up on a stone ledge, with steps down.','Good: going down to the forge means something.")
assert not re.search(r'\bhill\b',h,re.I),[h[m.start()-60:m.end()+40] for m in re.finditer(r'\bhill\b',h,re.I)]
# Explain: both versions, side by side. The bubble one is the storyboard's.
sw("ph?at(27,144-52*.36,.36,josh)+R(32,133,3,4.5)","ph?at(20,143-52*.3,.3,josh)+R(24.2,133.5,2.6,4)")
sw("const ED=[[",r"""const bub=(k,t,s,ask,top,tail)=>{const[d,c,y]=WORDS[k];return`<div class="card p"><b>${t}</b><span>${s}</span><div class="screen"><div class="top"><span>One real bug</span><span class="pill">? Explain</span></div><div style="position:relative">${scene(P1,1,k)}<div class="words" style="position:absolute;left:4%;right:4%;top:${top}%;background:#fff;border:2px solid #222;border-radius:10px;padding:8px 10px;min-height:0">${ask}<div style="position:absolute;top:-8px;left:${tail}%;width:12px;height:12px;background:#fff;border:2px solid #222;border-right:0;border-bottom:0;transform:rotate(45deg)"></div></div></div><div class="words"><b>${d}</b>${c}<i>Why: ${y}</i></div><div class="btn"><span>☑ Keep explaining</span><span>▶ Keep going</span></div></div></div>`};
const ED=[[""")
import re
h,c=re.subn(r"<h2>Asking for help</h2>.*?,F\)\+'</div>'",lambda m:"""<h2>Asking for help: A, in the words</h2><p>The answer takes the place of the words under the farm, so nothing ever covers the farm. Claude would pick this one.</p><div class="row">'+card(1,'solo','Press Explain',"What's happening right now?",E)+card(1,'today','Tap a place','What is this thing? Here, farmhand.',F)+'</div><h2>Asking for help: B, in a bubble</h2><p>The answer pops up on the farm and points at the thing, like on the storyboard.</p><div class="row">'+bub('solo','Press Explain',"What's happening right now?",E,57,40)+bub('today','Tap a place','What is this thing? Here, farmhand.',F,57,18)+'</div>'""",h,flags=re.S)
assert c==1,c
# after the storyboard's three half-built things: two under my desk, farmhand half built on its lot
sw("""R(x+w*.34-6,y+h*.92-10,12,10,'#fff','stroke-dasharray="2 1.5"')+R(x+w*.34-6,y+h*.92-4,12,4,'#bbb')""","""[-1,1].map(d=>{const q=ph?8:12,m=x+w*.34+d*(q/2+1)-q/2,b=y+h*.92;return d<0&&st.now?R(m,b-10,q,10)+T(m+q/2,b-2,'✓',8,'font-weight:700'):R(m,b-10,q,10,'#fff','stroke-dasharray="2 1.5"')+R(m,b-4,q,4,'#bbb')}).join('')""")
sw("const f=P.farmhand;if(st.now)","const f=P.farmhand;if(!st.fh)o+=R(f[0],f[1],f[2],f[3]*.68,'#fff','stroke-dasharray=\"3 2\"')+R(f[0],f[1]+f[3]*.68,f[2],f[3]*.32,'#bbb')+T(f[0]+f[2]/2,f[1]+f[3]*.55,'farmhand',ph?5.6:8.4);if(st.now)")
sw("const iss=(x,y,c)=>R(x,y,8,10)","const iss=(x,y,c,hi)=>R(x,y,8,10,hi?'#ffe27a':'#fff')")
sw("P.board[1]+P.board[3]-(ph?23:18),c))","P.board[1]+P.board[3]-(ph?23:18),c,st.walk&&c=='!'))")
sw("One screen of the farm, at five moments from the storyboard.","One screen of the farm, at five moments from the storyboard. Two half-built things sit under my desk, and farmhand is half built on its own lot until Dec 6.")
sw("This one has the most words of any moment.","The fix was already at the forge.")
sw("I'm away, so the house is dark. The bug came back, and nobody's on it.","I'm away, so the house is dark. The bug came back, and nobody's on it. farmhand is still half built.")
sw("Still away. Claude walks from farmhand to the forge.","Still away. Claude walks from farmhand to the forge, and the issue from Nov 21 lights up.")
sw("mill and skift are here, and farmhand has boxes by the door.","mill and skift are here, and farmhand has boxes by the door. One thing under the desk is finished, and the other is still half built.")
sw("<b>farmhand</b>Investigates reports while I'm away. It's Claude on a timer.","<b>farmhand</b>Claude on a timer. It looks into issues while I'm away, and only leaves comments.")
sw("Claude would pick this one.","I picked this one.")
sw("Asking for help: B, in a bubble","Not picked: B, in a bubble")
sw("The six I started from.","The six I started from, before putting them together.")
sw("const W1={...home,","const W1={...home,lane:'M267 40V60H236',");sw("const P1={...ph0,","const P1={...ph0,lane:'M91 31V42',")
sw("One screen of the farm, at five moments from the storyboard.","One screen of the farm, at five moments from the storyboard. Every place has a road from the first day, even an empty lot or a place nobody visits.")
# From Josh's comments on the Story page, 2026-12-29: a road for me to leave by, and a bubble for where I went
sw("const[x,y,w,h]=P.home;o+=","const[x,y,w,h]=P.home;o+=`<path d=\"M${x+w} ${y+h-5}H${W}\" stroke=\"#cfcfcf\" stroke-width=\"${ph?4:5}\"/>`+(st.in?'':ph?R(76,127,28,16,'#fff','rx=\"3\"')+at(90,131,.2,josh):R(240,140,48,24,'#fff','rx=\"4\"')+at(264,146,.3,josh))+")
sw("The river means another machine.","The river means another machine, and the bridge over it is there from the start.")
sw("I'm away, so the house is dark. The bug came back","I'm away, so the house is dark. I left by the road on the right, and the bubble shows me somewhere else. The bug came back")
(S/'05f-layout-round-2.html').write_text(h)
