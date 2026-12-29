"""Storyboard, pulling back what later steps settled. Runs round2 first, then edits 04-storyboard.html."""
import pathlib,runpy
D=pathlib.Path(__file__).parent;S=D.parent
runpy.run_path(str(D/'round2.py'));f=S/'04-storyboard.html';h=f.read_text()
def sw(a,b,n=1):
    global h
    assert h.count(a)==n,(h.count(a),a);h=h.replace(a,b)
# helpers: my house around the desk (dark when I'm away), all six places, a phone
i=h.index("const mini=");j=h.index("\n",i)
h=h[:i]+r'''const room=(a,b,y,dark)=>R(a,y-98,b-a,98,{f:dark?'#a9a9a9':'#fff'})+`<path d="M${a-7} ${y-98}L${(a+b)/2} ${y-120}L${b+7} ${y-98}Z" fill="${dark?'#a9a9a9':'#fff'}" stroke="#222" stroke-width="2"/>`;
const tiny=(x,n,f)=>(n=='forge'?R(x-24,158,48,24,{f})+L(x-17,182,x-17,195)+L(x+17,182,x+17,195):R(x-22,167,44,28,{f})+`<path d="M${x-26} 167L${x} 150L${x+26} 167Z" fill="${f}" stroke="#222" stroke-width="2"/>`)+T(x,211,n,'s');
const mini=on=>G(195)+[['almanac',32],['mill',90],['farmhand',148],['forge',210],['Brent',270],['skift',328]].map(([n,x])=>tiny(x,n,on&&on!=n?'#ddd':'#fff')).join('')+R(172,187,8,8)+R(180,187,8,8)+R(176,179,8,8)+sign(148,150);
const phone=(x,y)=>L(x+4,y+22,x+15,y+18)+R(x+13,y+8,8,13,{r:1})+[[25,6,30,3],[26,14,32,14],[25,22,30,25]].map(([a,b,c,d])=>L(x+a,y+b,x+c,y+d)).join('');
const turn=btn(300,212,104,'Next turn ▶');'''+h[j:]
# six places, not four
i=h.index("T(12,20,'Today','b','start')+T(348,20,'2 of 4'");j=h.index(",\n",i)
h=h[:i]+"T(12,20,'Today','b','start')+T(348,20,'1 of 6','s','end')+mini('almanac')+R(14,32,196,54,{r:8})+T(26,51,'almanac','b','start')+T(26,67,'Watches things I care about and','s','start')+T(26,80,'writes down what needs attention.','s','start')+L(32,86,32,146)"+h[j:]
sw("lighting up one place at a time: Brent, almanac, the forge, farmhand. farmhand's moving sign is out.","lighting up one place at a time: almanac, mill, farmhand, the forge, Brent, skift. farmhand's moving sign is out.")
sw("a model, Josh.","Claude, me.")
sw("The date rolls back and farmhand's place turns into an empty lot.","The date rolls back. farmhand's place turns into an empty lot, and so do mill's and skift's.")
# Nov 12: no gate, I walk it over
i=h.index("+R(96,162,48,28)+T(120,180,'the fix','s')");j=h.index("+board(300,190,sheet(300,133,'✓'))",i)
h=h[:i]+"+josh(140,138)+R(154,148,46,24)+T(177,164,'the fix','s')+arr(208,166,244,166)"+h[j:]
sw('["3. Josh closes it",date(\'Nov 12\')+G(190)+desk','["3. I close it",date(\'Nov 12\')+G(190)+room(6,92,190)+desk')
sw("The fix goes through Josh's gate. The issue gets closed. Under the desk is something else Josh started, and a few sticky notes of friction are building up.","I take the fix to the forge and close the issue. Under my desk is something else I started, and a few sticky notes of friction are building up.")
i=h.index('["3. I close it"');j=h.index("+bars(5)",i);h=h[:j]+h[j+8:]
# the stops
sw("+board(308,190,sheet(286,133,'✓')),\n","+board(308,190,sheet(286,133,'✓'))+turn,\n")
sw("the old closed issue is still at the forge.\"","the old closed issue is still at the forge. The story stops here until you press Next turn.\"")
# the quiet: the house goes dark and the dates flip
sw('["The wait: it\'s how Josh works","Josh: it\'s a good way to show how spurty my work tends to be. The bars are Josh\'s real commits per day, all local repos together."','["The wait: it\'s how I work","A good way to show how spurty my work tends to be. The house is where my interactive sessions run. Lit means I\'m working in them, at the desk or from my phone. Dark means I\'m away."')
sw("date('Nov 27')+G(190)+desk(70,190)","date('Nov 22, 23, 24 ... Dec 5')+G(190)+room(22,118,190,1)+desk(70,190)")
sw("{d:1})+T(180,112,'empty lot','s')+bars(20)","{d:1})+T(180,112,'empty lot','s')+turn")
sw("The desk is empty. The bug came back on Nov 21, and it sits there. So do the half-built thing and the notes.","My house goes dark and the dates flip by. The bug came back on Nov 21, and it sits there. So do the half-built thing and the notes. It stops here too.")
sw("date('Dec 6')+G(190)+desk(60,190)","date('Dec 6')+G(190)+room(14,142,190)+desk(60,190)")
sw("+bars(29)","")
sw("Josh is back, and this time builds something that works when nobody's at the desk.","I'm back, and this time I build something that works when nobody's at the desk.")
# Dec 7 and 9
sw("+T(66,212,'Josh is away','s')","+T(12,212,\"I'm away, so my house is dark\",'s','start')+turn")
sw("It walks over by itself. Different cause, harmless, and Brent already recovered.","It walks over by itself. Different cause, and it's harmless. The third stop.")
sw('["6. Josh closes it"','["6. I close it"')
sw("+desk(140,190)+half(140,190)","+room(97,183,190)+desk(140,190)+half(140,190)")
sw("say(62,92,110,['I think it can close'])","say(42,104,70,['I think it','can close'])")
sw("farmhand only suggested it. Josh does the closing.","farmhand only suggested it. I do the closing.")
sw("Those get done in interactive sessions, when Josh sits down.","Those get done in interactive sessions, when I sit down.")
# a burst, partly from my phone: the house is my computer, so it stays lit while Claude sessions run in it
i=h.index("date('Nov 11')");j=h.index(",\n",i)
h=h[:i]+"date('Nov 11')+G(190)+room(8,136,190)+desk(48,190)+half(48,190)+notes(48,190,2)+model(110,138)+josh(166,138)+phone(166,138)+board(302,190,sheet(302,133,'!'))+model(227,138)+R(140,28,124,62,{r:8})+R(152,48,38,24)+T(171,64,'in','s')+R(213,48,38,24)+T(232,64,'out','s')+arr(192,60,210,60)+P('M232 46Q202 20 174 43')+P('M175 33L173 44L183 44')+L(222,90,226,156)"+h[j:]
sw("It reads the issue and works out what went wrong.","It reads the issue and works out what went wrong. I've wandered off with my phone, but the house stays lit, because my interactive sessions are still running in there.")
i=h.index(' ["Back to today"');j=h.index(",\n",i)
h=h[:i]+''' ["Back to today",date('')+mini()+R(12,10,214,80,{r:8,f:'#fff'})+T(24,29,'farmhand','b','start')+T(24,46,"Investigates reports while I'm away.",'s','start')+T(24,72,'Moving to mill. Still open today.','s','start')+`<g transform="translate(-164 -4)">${P('M318 184L318 202L323 197L327 206L331 204L327 195L334 195Z','style="fill:#222"')}</g>`'''+h[j:]
sw("The story catches up to now, and the moving sign is out.","The story catches up to now. mill and skift have arrived, and farmhand's moving sign is out.")
sw('Josh: I want them thinking about what they can do in their own setup, and whether they have ideas for mine.',"I want you thinking about what you could do in your own setup, and whether you have ideas for mine.")
sw("Back on Josh's farm,","Back on my farm,")
sw("date('Today')+mini()+boxes(236,195)+sign(300,127)+btn","date('Today')+mini()+btn")
sw("T(52,40,'Josh','','start')","T(52,40,'me','','start')")
sw("The opening: Josh's pick","The opening")
# Explain: the answer takes the place of the words under the farm, and the place it's about lights up
i=h.index("const mini=");h=h[:i]+r"""const up=(s,dy)=>`<g transform="translate(0 ${-dy})">${s}</g>`;
const words=(t,a,x='')=>R(10,132,340,90,{f:'#eee'})+T(22,150,t,'b','start')+a.map((l,i)=>T(22,167+i*14,l,'s','start')).join('')+x;
const go=btn(290,204,104,'▶ Keep going');
const point=(x,y)=>`<g transform="translate(${x-318} ${y-184})">${P('M318 184L318 202L323 197L327 206L331 204L327 195L334 195Z','style="fill:#222"')}</g>`;
"""+h[i:]
def card(title,scene,cap=None):
    """Redraw one card, and keep its caption unless a new one is given."""
    global h
    i=h.index(' ["'+title+'"');j=h.index("\n",i);k=h.index("\n",j+1)
    h=h[:i]+' ["'+title+'",'+scene+","+h[j:] if cap is None else h[:i]+' ["'+title+'",'+scene+',\n  "'+cap+'","",""'+h[h.index("]",j):]
small="up(brent('x x x x x x x')+G(190)+house(165,190,'almanac'%s)+board(308,190),68)"
card("Ask about the moment","date('Nov 10 (paused)')+`<g transform=\"translate(-98 0)\">${help}</g>`+"+small%""+"+words(\"What's happening\",['almanac spotted 7 failed calls and is filing them.'],R(22,196,12,12)+T(28,206,'✓','s')+T(40,206,'keep explaining','s','start')+T(22,190,'Back to the welcome page','s','start')+go)",
 "<i>What's happening right now?</i> Press Explain. The answer takes the place of the words, so it never covers the farm. It changes with every beat.")
card("Ask about a place","date('Nov 10 (paused)')+up(brent('x x x x x x x')+G(190)+R(118,124,94,72,{r:8,f:'#fff3b8'})+house(165,190,'almanac')+board(308,190),68)+words('almanac',['Watches things I care about and writes down','what needs attention.'],go)+point(176,108)",
 "<i>What is this thing?</i> Click it. It lights up, and the answer goes in the same spot. The answer is the same all story long.")
card("The places, one at a time","T(12,20,'Today','b','start')+T(348,20,'1 of 6','s','end')+up(mini('almanac'),90)+words('almanac',['Watches things I care about and writes down','what needs attention.'],btn(290,204,104,'Next ▶'))")
card("Back to today","date('Today')+up(R(120,122,58,94,{r:8,f:'#fff3b8'})+mini(),90)+words('farmhand',[\"Investigates reports while I'm away.\",'Moving to mill. Still open today.'],go)+point(158,92)")
sw("The rest still happens when I sit down.","The rest still happens in my interactive sessions.")
sw("Those get done in interactive sessions, when I sit down.","Those get done in my interactive sessions, when I'm around to steer.")
f.write_text(h)
