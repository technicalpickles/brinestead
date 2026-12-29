"""Motion, matched to the agreed layout. Reads 06-motion-round-1.html, writes 06-motion.html. Dec 6 is 6.5s, was 4.5. The other lengths are unchanged."""
import pathlib,re
S=pathlib.Path(__file__).parent.parent;h=(S/'06-motion-round-1.html').read_text()
def sw(a,b,n=1):
    global h
    assert h.count(a)==n,(h.count(a),a);h=h.replace(a,b)
# no hill: the laptop's yard wraps around the front, and a short straight path joins my house to the forge
h,c=re.subn(r"hill:'[^']*',",'',h);assert c==2
sw("lz:[5,5,102,82],hz:[193,5,102,78]","yard:'M5 5H107V85H295V166H5Z',out:[52,140],lz:[5,5,102,82],hz:[193,5,102,75]")
sw("lz:[3,4,41,80],hz:[84,4,33,59]","yard:'M3 4H44V84H117V128H3Z',out:[9.5,113],lz:[3,4,41,80],hz:[84,4,33,59]")
sw("trail:'M206 132C238 126 206 100 176 90C160 85 149 84 149 76'","trail:'M149 90V74'")
sw("trail:'M99 119C116 108 88 92 62 82V76'","trail:'M62 91V74'")
sw("down:'M206 132C238 126 206 100 176 90C160 85 149 84 149 70'","down:'M149 122V70'")
sw("down:'M99 119C116 108 88 92 62 82V64'","down:'M62 114V64'")
sw("""`<path d="${g.hill}" fill="#ececec" stroke="#222" stroke-width="1.2"/>`+rd(g.trail)""","rd(g.trail)")
sw("zone(g.lz,'my laptop','#f2f2f2')","`<path d=\"${g.yard}\" fill=\"#f2f2f2\" stroke=\"#777\" stroke-dasharray=\"2 3\" stroke-linejoin=\"round\"/>`+(ph?'':T(g.lz[0]+g.lz[2]/2+6,g.lz[1]+10,'my laptop',8,'font-weight:700'))")
# Nov 11: I'm out in the yard with my phone, and my interactive sessions keep the house lit
sw("f:s=>({lit:1,n:2,model:","f:s=>({lit:1,out:1,n:2,model:")
sw("if(L&&st.josh==null)o+=actor([hx+hw*.64,hy+hh*.68],'josh');","if(L&&st.out){const[x,y]=g.out;o+=actor([hx+hw*.64,hy+hh*.68],'model')+actor([x,y],'josh')+R(x+(ph?6:7),y-(ph?2.5:3.5),ph?2.4:4,ph?4.5:6.5,'#222')}else if(L&&st.josh==null)o+=actor([hx+hw*.64,hy+hh*.68],'josh');")
sw("I take the fix down and close the issue.","I take the fix to the forge and close the issue.")
sw("Those get done when I sit down.","Those get done in my interactive sessions, when I'm around to steer.")
# Josh's comments on this page, 2026-12-29. Words come from words.py.
import sys,json
sys.path.insert(0,str(S/'review'));from words import W
D=dict(nov10='Nov 10',nov11='Nov 11',nov12='Nov 12',quiet='quiet',dec6='Dec 6',dec7='Dec 7',dec9='Dec 9',today='Today')
for k,v in W.items():
    for key,js in(('what','c'),('why','y')):
        if key in v:
            i=h.index("{d:'%s'"%D[k]);a=h.index(js+':"',i)+2;b=h.index('",',a)+1;h=h[:a]+json.dumps(v[key],ensure_ascii=False)+h[b:]
# Nov 10: almanac does the looking, so the dashes run from almanac to Brent
sw('stroke-dashoffset="${s*12}"','stroke-dashoffset="${-s*12}"')
# Nov 12: the fix is already at the forge, and I walk over with nothing in hand
sw("fix:s<2.9,b:s>2.9?'✓':'!'","b:s>2.9?'✓F':'!f'")
sw("const sh=[...st.b];sh.forEach((c,k)=>{const x=bx+bw/2-sh.length*6.5+k*13+1;o+=R(x,by+bh-19,11,15,c=='!'?'#fff':'#ddd')+T(x+5.5,by+bh-8,c,10,'font-weight:700')});","const sh=[...st.b],wd=c=>/f/i.test(c)?(ph?15:19):11;let sx=bx+bw/2-sh.reduce((a,c)=>a+wd(c)+2,0)/2+1;sh.forEach(c=>{const w=wd(c),f=/f/i.test(c);o+=R(sx,by+bh-19,w,15,c=='!'?(st.hi?'#ffe27a':'#fff'):c=='f'?'#fff':'#ddd')+T(sx+w/2,by+bh-8,f?'fix':c,f?8:10,'font-weight:700');sx+=w+2});")
# half-built things: two in my house, and farmhand on its lot. b0 is how far along farmhand is.
sw("+R(hx+hw*.78,hy+hh*.46,hw*.15,hh*.4,'#fff','stroke-dasharray=\"3 2\"')+R(hx+hw*.78,hy+hh*.68,hw*.15,hh*.18,'#bbb')","+[.75,.87].map((d,k)=>{const x=hx+hw*d,w=hw*.1;return!k&&st.done?R(x,hy+hh*.46,w,hh*.4)+T(x+w/2,hy+hh*.74,'✓',8,'font-weight:700'):R(x,hy+hh*.46,w,hh*.4,'#fff','stroke-dasharray=\"3 2\"')+R(x,hy+hh*.68,w,hh*.18,'#bbb')}).join('')")
sw("room(g.farmhand,'farmhand',st.fh||0,z)","lot(g.farmhand,st.fh||0,st.glow,ph)")
sw("const actor=","const lot=(a,p,glow,ph)=>{const[x,y,w,h]=a,wall=.32+.68*seg(p,0,.6),roof=seg(p,.6,.85),rh=ph?3.5:5;return R(x,y,w,h,'#fff','stroke-dasharray=\"3 2\"')+R(x,y+h*(1-wall),w,h*wall,p>=1?(glow?'#ffe27a':'#e2e2e2'):'#bbb')+(roof>0?`<path d=\"M${x-2} ${y}L${x+w/2} ${y-rh*roof}L${x+w+2} ${y}Z\" fill=\"#777\" stroke=\"#222\"/>`:'')+T(x+w/2,y+h/2+(p>0?3:1),'farmhand',ph?5.2:8.6)};\nconst actor=")
# the quiet: farmhand keeps asking, and nobody's there to say ok
sw("+rd(g.trail)" if h.count("+rd(g.trail)")==1 else "o+=rd(g.trail);","o+=rd(g.trail);if(st.ask){const f=g.farmhand,x=f[0]+f[2]/2,y=f[1]+f[3]+3;o+=R(x-11,y,22,11,'#fff','rx=\"4\"')+T(x,y+8.5,'ok?',8,'font-weight:700')}")
sw("lit:s<.8,gone:s>=.8,n:5,b:'✓!',date","lit:s<.8,gone:s>=.8,n:5,b:'✓!',ask:s>1.2&&s%1.2<.75,date")
# Dec 6: I walk over and build it: walls, roof, light
sw("m:4.5,","m:6.5,")
sw("n:5+Math.floor(seg(s,1,4)*3),b:'✓!',fh:seg(s,1.4,3.6)})","n:5+Math.floor(seg(s,1,4)*3),b:'✓!',fh:seg(s,2.1,4.8),glow:1,build:s>.6?trip(s,.7,2.1,5.2,6.4)??0:null,hit:s>2.1&&s<4.3})")
sw("else if(L&&st.josh==null)","else if(L&&st.josh==null&&!(st.build>0))")
sw(" if(st.helper!=null)"," if(st.build>0){const[x,y]=at(g.lot,st.build);o+=actor([x,y],'josh');if(st.hit){const u=Math.sin(s*14)*2.5;o+=`<path d=\"M${x-3} ${y-4}L${x-7} ${y-10+u}\" stroke=\"#222\" stroke-width=\"1.6\"/>`+R(x-11,y-13+u,7,4,'#222')}}\n if(st.helper!=null)")
sw("down:'M149 122V70'","down:'M149 122V70',lot:'M149 122V76H106'")
sw("down:'M62 114V64'","down:'M62 114V64',lot:'M62 114V76H42'")
# Dec 7: the issue from Nov 21 lights up while farmhand looks at it. Dec 9: one half-built thing is finished.
sw("helper:trip(s,1.3,3.1,5.8,7.4),say:s>3.6&&s<5.8?'build nothing':''","helper:trip(s,1.3,3.1,5.8,7.4),hi:s>2.6&&s<5.8,say:s>3.9&&s<5.8?'nothing to build':''")
sw("lit:1,n:6,fh:1,josh:","lit:1,n:6,fh:1,done:s>.3,josh:")
sw("lit:1,n:6,fh:1,b:'✓✓',sk:","lit:1,n:6,fh:1,done:1,b:'✓✓',sk:")
(S/'06-motion.html').write_text(h)
