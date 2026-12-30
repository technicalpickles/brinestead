"""Storyboard, after Josh's motion comments (2026-12-29). Runs round3 first, then edits 04-storyboard.html."""
import pathlib,runpy
D=pathlib.Path(__file__).parent;f=D.parent/'04-storyboard.html'
runpy.run_path(str(D/'round3.py'));h=f.read_text()
def sw(a,b,n=1):
    global h
    assert h.count(a)==n,(h.count(a),a);h=h.replace(a,b)
# three things half built: two under my desk, and farmhand on its lot. Solid part is done, dashed part isn't.
sw("const S=[",r"""const slim=(x,y,done)=>done?R(x-10,y-30,20,30)+T(x,y-11,'✓','b'):R(x-10,y-30,20,30,{d:1})+R(x-10,y-12,20,12,{f:'#bbb'});
const two=(x,y,a)=>slim(x-12,y,a)+slim(x+12,y);
const lot=(x,y)=>house(x,y,'',{d:1})+R(x-34,y-15,68,15,{f:'#bbb'})+T(x,y-22,'farmhand','s');
const S=[""")
sw("half(166,200)","slim(141,200)+slim(166,200)+slim(191,200)")
sw("half(48,190)","two(48,190)",2)
sw("half(70,190)","two(70,190)")
sw("half(60,190)","two(60,190)")
sw("half(140,190)","two(140,190,1)")
# the story in short
sw("right as I go quiet for two weeks.</p>","right as I go quiet for two weeks, with three things half built.</p>")
sw("When I'm back, I build a helper that can look into things while I'm away.","When I'm back, I finish one of them: a helper that can look into things while I'm away.")
sw("is the helper I build. It's Claude on a timer.","is Claude on a timer. It looks into issues while I'm away.")
# rewind: farmhand was started on Nov 9
sw("house(306,195,'farmhand',{d:1})+T(306,120,'not built yet','s')","lot(306,195)+T(306,120,'just started','s')")
sw("farmhand's place turns into an empty lot, and so do mill's and skift's.","farmhand goes back to being barely started, and mill's and skift's places turn into empty lots.")
# Nov 10: almanac does the looking
sw("almanac sees them and sends one issue to the forge.","almanac goes and looks, finds them, and sends one issue to the forge.")
# Nov 12: the fix is already at the forge
sw("+R(154,148,46,24)+T(177,164,'the fix','s')+arr(208,166,244,166)+board(300,190,sheet(300,133,'✓'))","+arr(166,166,240,166)+board(300,190,sheet(274,133,'✓')+R(292,121,48,24)+T(316,137,'the fix','s'))")
sw("I take the fix to the forge and close the issue. Under my desk is something else I started, and a few sticky notes of friction are building up.","Claude wrote the fix in a session I was running. It's waiting at the forge, so I walk over, merge it and close the issue. A few sticky notes of friction are building up on my desk.")
i=h.index(' ["4. It\'s back"')
h=h[:i]+''' ["Meanwhile: three things I've started",date('Nov 12, in the background')+G(172)+room(8,208,172)+desk(108,172)+notes(108,172,3)+slim(48,172)+slim(168,172)+T(48,188,'closes its','s')+T(48,201,'own tasks','s')+T(168,188,'secret','s')+T(168,201,'redactor','s')+lot(290,172)+T(290,188,'works while','s')+T(290,201,"I'm away",'s'),
  "Not a step, just what's sitting around while the bug gets fixed. All three are real. Click one and it says what it is, with a link to its pull request if it has one. In the other pictures, two are under my desk and farmhand is on its lot.","","<br>Closes its own tasks: when a check recovers, brinestead closes the task it filed.<br>Secret redactor: a Claude Code plugin that keeps passwords out of saved sessions.<br>farmhand: Claude on a timer. It looks into issues while I'm away, and only leaves comments."],
'''+h[i:]
# the quiet
sw("house(180,190,'farmhand',{d:1})+T(180,112,'empty lot','s')","lot(180,190)+T(180,112,'needs my ok','s')")
sw("So do the half-built thing and the notes. It stops here too.","So do a few things I'd started. farmhand is one of them. It does nothing unless I'm there to approve its GitHub access, and I'm not. It stops here too.")
# Dec 6: finish farmhand while you watch
sw("+room(14,142,190)+desk(60,190)+two(60,190)+notes(60,190,8)+josh(118,138)+house(205,190,'farmhand')+T(205,112,'new!','b')","+room(8,100,190)+desk(54,190)+two(54,190)+notes(54,190,8)+josh(134,138)+L(146,160,154,146)+R(147,139,14,8,{f:'#222'})+house(212,190,'',{d:1})+R(178,150,68,40)+T(212,174,'farmhand','s')+T(212,98,'walls, roof,','s')+T(212,112,'light on','s')")
sw("I'm back, and this time I build something that works when nobody's at the desk. More use, more notes.","I'm back, and I finish farmhand while you watch: walls, roof, then the light comes on. Until now it did nothing unless I was there to approve its GitHub access. Now it has its own login, so it can work while I'm away. More use, more notes.")
sw("Or I can do small bits here and there.`","Or I can do small bits here and there. mill does this kind of work too, but it wasn't ready for my setup yet.`")
# Dec 7: which issue, and how it connects to the first one
sw("board(300,190,sheet(300,133,'!'))+model(222,138)","board(300,190,sheet(276,133,'✓')+R(312,120,20,26,{f:'#fff3b8'})+T(322,138,'!','b'))+T(300,178,'from Nov 21','s')+model(222,138)")
sw("It walks over by itself. Different cause, and it's harmless. The third stop.","farmhand picks up the issue from Nov 21, and that issue lights up while it looks. It looks like the same failure as the first one, but this time the cause is different, and harmless. Its answer: nothing to build. The third stop.")
sw('"5. farmhand says: build nothing"','"5. farmhand says: nothing to build"')
sw("It says to build nothing, and I close the issue.","It says there's nothing to build, and I close the issue.")
# Dec 9 and today: one more finished, one still waiting
sw("The half-built thing and the notes are still there. Those get done","Brinestead closing its own tasks is finished too. The secret redactor and the notes are still there. Those get done")
sw("farmhand's moving sign is out. Click any place and it explains itself.","farmhand's moving sign is out. The notes and one of those half-built things, the secret redactor, are still on my desk. Click any place and it explains itself.")
sw("farmhand only suggested it. I do the closing.","farmhand's answer: it's harmless. One call failed, and Brent got past it by itself. There's nothing to fix, so I close the issue.")
# farmhand is described the same way everywhere
sw("farmhand is Claude on a timer. It works when I'm not using Claude, and it only leaves comments.","farmhand is Claude on a timer. It looks into issues while I'm away, and only leaves comments.")
sw("[\"Investigates reports while I'm away.\",'Moving to mill. Still open today.']","[\"Claude on a timer. Looks into issues while I'm away,\",'and only leaves comments.','Moving to mill. Still open today.']")
# legend: failed calls, sticky notes, half-built things
sw('<svg viewBox="368 0 368 74" id="key2"></svg>','<svg viewBox="368 0 368 74" id="key2"></svg><svg viewBox="736 0 368 74" id="key3"></svg>')
sw("document.getElementById('key2').innerHTML=","document.getElementById('key3').innerHTML=T(768,45,'x x','b')+T(784,45,'failed call','','start')+R(872,35,9,9,{f:'#ddd'})+T(888,45,'sticky note','','start')+slim(988,55)+T(1005,45,'half built','','start');\ndocument.getElementById('key2').innerHTML=")
# Nov 11: who does it. An interactive Claude Code session I started, and it did the digging by itself
sw("2. A model finds the cause","2. Claude finds the cause")
sw("It reads the issue and works out what went wrong. I've wandered off with my phone, but the house stays lit, because my interactive sessions are still running in there.","I ask Claude Code to work through the open issues, and it finds the cause of this one by itself. I've wandered off with my phone, but the house stays lit, because my interactive sessions are still running in there.")
sw("so that's where I use a model.","so that's where I use an agent.")
# From Josh's comments on the Story page, 2026-12-29. These are about what happens, so they start here.
sw("arr(128,125,98,120)","R(98,98,11,14)+R(114,98,11,14,{f:'#bbb'})+arr(96,122,134,122)")
sw("almanac goes and looks, finds them, and sends one issue to the forge.","almanac reads Brent's logs, finds them, and sends one issue to the forge.")
sw("model(227,138)","model(232,138)+R(222,124,20,33,{r:2})+`<g transform=\"translate(232 138) scale(.55)\">${josh(0,0).slice(body(0,0).length)}</g>`+`<circle cx=\"228\" cy=\"151\" r=\"2.5\"/><circle cx=\"236\" cy=\"151\" r=\"2.5\" fill=\"#fff\" stroke=\"#222\"/>`+P('M217 134Q213 140 217 146M212 131Q206 140 212 149')")
sw("L(222,90,226,156)","L(222,90,230,122)")
sw("I've wandered off with my phone, but the house","I've wandered off with my phone, so Claude carries my phone on its back, with me on the call. The house")
sw("The house stays lit, because","The house stays lit too, because")
sw("so I walk over, merge it","so I ride over in my chair, merge it")
sw("T(180,112,'needs my ok','s')","T(180,98,'confirm? someone?','s')+T(180,112,'anyone?','s')+`<g transform=\"translate(236 165) scale(.55)\">${model(0,0)}</g>`+R(14,196,74,34,{r:6})+`<g transform=\"translate(34 208) scale(.4)\">${josh(0,0)}</g>`+R(48,214,8,8)+T(94,217,'me, somewhere else','s','start')")
sw("It does nothing unless I'm there to approve its GitHub access, and I'm not. It stops here too.","It does nothing unless I'm there to approve its GitHub access, and I'm not. Claude keeps asking, and gets a little sad about it. A bubble shows me somewhere else, doing other things. It stops here too.")
sw("<li><b>farmhand</b> is Claude on a timer. It looks into issues while I'm away.</li></ul>","<li><b>farmhand</b> is Claude on a timer. It looks into issues while I'm away.</li><li><b>Whoever Claude has along</b> is the one driving: me in my chair, me on a phone call, or a jar with a clock on it when it's a timer.</li></ul>")
sw("josh(140,138)+arr(166,166,240,166)","josh(140,134)+P('M122 150V176H152M137 176V184')+`<circle cx=\"128\" cy=\"186\" r=\"4\"/><circle cx=\"146\" cy=\"186\" r=\"4\"/>`+L(152,176,166,176)+`<g transform=\"translate(180 154) scale(.72)\">${model(0,0)}</g>`+arr(202,166,240,166)")
f.write_text(h)
