// The farm itself: where everything sits, and one still picture of it. Needs the art (farm.html) and the cast helpers (cast.js).
// The laptop's yard is the left side and the whole front. A hedge separates it from the forge. The river means another machine.
const WIDE={W:360,H:204,hz:36,sun:[190,30],moon:[292,14],almanac:[26,92],mill:[104,90],farmhand:[70,126],github:[190,110],brent:[326,90],skift:[272,114],home:[150,200],out:[54,186],pad:[39,101],cart:[104,141],bubble:[318,170],
 hedge:128,river:234,rw:11,front:141,lane:126,path:203,helper:[172,132],lamps:[[142,124],[222,124]],flags:[[56,60,'L'],[246,62,'H'],[136,74,'O']],
 trees:[[7,142,2],[24,152,1],[9,166,1],[28,174,2],[8,190,2],[25,202,1],[350,166,2],[334,174,1],[352,186,1],[336,196,2],[318,184,1],[296,190,1]],names:[['my laptop',262,178],['my homelab',313,118]],under:{farmhand:[70,146]}};
const PHONE={W:220,H:236,hz:28,sun:[116,26],moon:[172,13],almanac:[25,86],mill:[63,134],farmhand:[22,146],github:[114,136],brent:[190,86],skift:[190,138],home:[78,232],out:[16,208],pad:[38,95],cart:[60,159],bubble:[186,196],brentPath:211,
 hedge:80,river:150,rw:8,front:167,lane:150,path:127,helper:[115,156],lamps:[[90,149],[143,149]],flags:[[60,50,'L'],[161,52,'H'],[86,88,'O']],
 trees:[[146,190,1],[208,186,2],[190,196,1],[210,208,1],[158,212,2],[194,222,2],[212,226,1],[172,227,1]],names:[],under:{farmhand:[22,169],mill:[60,169]}};
const PLACES={almanac:['almanac',60],mill:['mill',64],farmhand:['farmhand',45],github:['the forge',46],brent:['Brent',47],skift:['skift',43]};
const LITWIN={mill:[[-3,-25]],farmhand:[[-12,-15]],brent:[[-12,-16]]};
function lot(c,x,y){for(const p of[-19,-7,5,17])R(c,x+p,y-9,2,9,'#a8764a');R(c,x-19,y-7,38,1,'#e3b3ca');R(c,x-15,y-3,9,2,'#8a5638');R(c,x+2,y-2,6,2,'#6f5aa8')}
function flagpole(c,x,y,k){R(c,x,y-18,1,18,C.ink);R(c,x+1,y-18,13,9,C.bg);R(c,x+1,y-17,12,7,k=='L'?C.mag:k=='H'?C.amber:C.mint);
 if(k=='L'){R(c,x+4,y-16,6,3,C.bg);R(c,x+3,y-12,8,1,C.bg)}else if(k=='H'){R(c,x+4,y-16,6,2,C.bg);R(c,x+4,y-13,6,2,C.bg);R(c,x+8,y-16,1,1,C.mint)}else{R(c,x+5,y-16,4,5,C.bg);R(c,x+4,y-15,6,3,C.bg);R(c,x+4,y-14,6,1,C.mint);R(c,x+6,y-16,1,5,C.mint)}}
// Something I started: posts and a low wall. Finished: a whole box with a check on it.
function project(c,x,y,done){if(done){R(c,x,y-8,9,8,C.bg);R(c,x+1,y-7,7,6,C.mint);R(c,x+2,y-4,1,1,C.bg);R(c,x+3,y-3,1,1,C.bg);R(c,x+4,y-4,1,1,C.bg);R(c,x+5,y-5,1,1,C.bg);R(c,x+6,y-6,1,1,C.bg);return}
 R(c,x,y-9,9,9,'#2b1a1c');R(c,x+1,y-8,3,7,'#ffe9b8');R(c,x+5,y-8,3,7,'#ffe9b8');R(c,x+1,y-3,7,2,'#e0568a')}
// My house, open at the front so you can see the desk. who: 'me', 'claude' or nobody.
function homestead(c,x,y,o){const{on,who,n,things=[0,0],t=0}=o,f=y-3;
 wall(c,x-42,y-35,84,35,'#b5714e','#8a5038');R(c,x+25,y-55,8,20,C.bg);R(c,x+26,y-54,6,19,'#8a5038');gable(c,x,y-51,92,15,'#7a5cc0','#5d4498');
 R(c,x-38,y-33,61,31,C.bg);R(c,x-37,y-32,59,29,on?'#ffdf98':'#4c4468');R(c,x-37,f-2,59,2,on?'#c98a5a':'#3a3150');
 for(let i=0;i<n;i++)R(c,x+9+i%3*4,y-31+Math.floor(i/3)*4,3,3,on?['#ff7fc4','#38b68c','#ff9f3f'][i%3]:'#8f86b0');
 const d=x-14,boxes=()=>{project(c,d+1,f,things[0]);project(c,d+11,f,things[1])};c.save();c.beginPath();c.rect(x-37,y-32,59,29);c.clip();
 who=='me'?atDesk(c,d,f,t,boxes):desk(c,d,f,t,null,null,boxes);if(!on)R(c,d+4,f-24,15,11,'#1a1630');c.restore();
 if(who=='claude'){shade(c,x+14,f,14);claude(c,x+14,f,{blink:t%3.1>2.95,eye:-1,hop:t%4.6>4.45?1:0})}
 door(c,x+32,y,C.pickleD)}
// One building at its spot. t runs its motion; page 6 is a still picture, so it always asks for the same moment.
const MOVES=['almanac','mill','farmhand','brent'];
function building(g,n,P,m,t){const[x,y]=P[n],on=m.run.includes(n);
 if(n=='farmhand'&&!on)return half(g,x,y);if(!on)return lot(g,x,y);if(n=='almanac')return almanacHouse(g,x+14,y,t,m.book);if(n=='farmhand'&&m.pack)return packing(g,x+8,y,t);
 BUILDINGS[n].draw(g,x,y,n=='mill'?m.turn??t:t,n=='github'?{issues:m.iss.map(i=>({closed:/c/i.test(i),comments:/[OC]/.test(i)}))}:{farmhand:1});
 if(n=='github'){m.iss.forEach((_,i)=>R(g,x-12+i*10,y-22,2,2,PAL.R));if(m.pr){put(g,S.pr,x-10,y-1);if(m.pr=='merged'){R(g,x-8,y-6,5,5,C.mint);R(g,x-6,y-4,1,1,C.bg)}}}}
// Running means a lit window and a pool of light.
function lights(c,n,x,y,day){const pw=day?.32:.66,amb=[255,190,95];if(!day)for(const[a,b]of LITWIN[n]||[])windowLit(c,x+a,y+b);
 if(n=='github')glow(c,x-7,y-14,30,24,day?amb:[255,120,210],pw);else if(n=='skift')glow(c,x-6,y-12,30,24,[110,230,120],pw);else glow(c,x-3,y-14,27,26,amb,pw);
 if(!day&&n!='github')glow(c,x,y+2,24,9,amb,.35)}
const tinted=(im,col)=>{const o=document.createElement('canvas');o.width=im.width;o.height=im.height;const q=o.getContext('2d');q.drawImage(im,0,0);q.globalCompositeOperation='multiply';q.fillStyle=col;q.fillRect(0,0,o.width,o.height);q.globalCompositeOperation='destination-in';q.drawImage(im,0,0);return o};
const SOIL={dirt:['#c9a08e','#ddb9a0','#a97f7c'],stone:['#8486b4','#9c9ecb','#666892']};
function scene(P,m){const{W,H,hz,hedge,river,rw,front:F,lane:L}=P,day=m.day,mood=day?SUNSET:NIGHT,cv=document.createElement('canvas');cv.width=W;cv.height=H;const c=cv.getContext('2d'),on=n=>m.run.includes(n);
 const tint=tinted,shown=m.live?['github','skift',...MOVES.filter(n=>n!='farmhand'&&!on(n))]:['mill','almanac','brent','github','farmhand','skift'];
 gradient(c,0,0,W,hz+6,mood.sky);if(!day)stars(c,0,0,W,hz-6,50);
 if(day)sun(c,...P.sun,22);else{ // a crescent moon, high up and well away from where the sun set
  const[mx,my]=P.moon;glow(c,mx-2,my,24,20,[200,180,255],.4);for(let j=-9;j<10;j++)for(let i=-9;i<10;i++)if(Math.hypot(i,j)<9.2&&Math.hypot(i-5,j+2)>8)R(c,mx+i,my+j,1,1,Math.hypot(i-3,j+1)>9?'#fffaf0':'#e4d6ff')}
 for(let x=0;x<W;x++){const y=hz-6+Math.round(Math.sin(x/21)*4+Math.sin(x/8)*1.5);R(c,x,y,1,16,mood.hill)}
 const[s,g]=layer(c),rd=seeded(11),top=hz+3;
 // grass for my laptop, dirt at the forge, stone for the homelab
 R(g,0,top,W,H,mood.gr[0]);R(g,0,top,W,1,mood.gr[1]);
 for(let i=0;i<W*H/48;i++){const x=rd()*W|0,y=hz+6+rd()*(H-hz)|0,q=rd();if(q<.5){R(g,x,y,1,2,mood.gr[1]);R(g,x+2,y+1,1,1,mood.gr[1])}else if(q<.92)R(g,x,y,2,1,mood.gr[2]);else{R(g,x,y,2,2,mood.fl[i%3]);R(g,x,y+2,1,1,mood.gr[2])}}
 const[dl,dm,dd]=SOIL.dirt,[sl,sm,sd]=SOIL.stone;
 R(g,hedge,top,river-hedge+4,F-top,dl);for(let i=0;i<(river-hedge)*(F-top)/40;i++){const x=hedge+4+rd()*(river-hedge-8)|0,y=top+2+rd()*(F-top-6)|0;R(g,x,y,rd()<.5?2:3,1,rd()<.5?dm:dd)}
 R(g,river+4,top,W,F-top,sl);for(let y=top,r=0;y<F;y+=6,r++){R(g,river+4,y,W,1,sd);for(let x=river+4+(r%2)*6;x<W;x+=12){R(g,x,y,1,6,sd);R(g,x+1,y+1,10,1,sm)}}
 // the river comes down beside the homelab and turns right under it
 const rx=y=>river+Math.round(Math.sin(y/14)*1.6),ry=x=>F-Math.round(rw/2)+Math.round(Math.sin(x/16)*1.4),bank=mood.gr[2],[w0,w1]=mood.water,wet=[];
 for(let y=top;y<F+3;y++){R(g,rx(y)-2,y,rw+4,1,bank)}for(let x=river+4;x<W;x++)R(g,x,ry(x)-2,1,rw+4,bank);
 for(let y=top;y<F;y++){R(g,rx(y),y,rw,1,w0);wet.push([rx(y),y,rw,1])}for(let x=river+2;x<W;x++){const a=x<river+rw?F:ry(x),h=ry(x)+rw-a;R(g,x,a,1,h,w0);wet.push([x,a,1,h])}
 for(let y=top;y<F-4;y++){if(y%6==0)R(g,rx(y)+2+y%4,y,4,1,w1);if(y%9==4)R(g,rx(y)+rw-4,y,3,1,w1)}for(let x=river+rw;x<W-5;x+=9){R(g,x,ry(x)+2+x%4,5,1,w1);R(g,x+4,ry(x)+rw-2,3,1,w1)}
 // one lane for everybody, and my own short path up to it
 const[p0,p1,p2]=mood.path,flat=(x,y,w,h)=>{R(g,x,y,w,h,p0);R(g,x,y,w,1,p1);R(g,x,y+h-1,w,1,p2)},up=(x,y,w,h)=>{R(g,x,y,w,h,p0);R(g,x,y,1,h,p1);R(g,x+w-1,y,1,h,p2)};
 const step={almanac:10,mill:-3,farmhand:4,github:10,skift:11};
 for(const n in step)if(P[n][1]<L)up(P[n][0]+step[n],P[n][1],6,L-P[n][1]+1);
 const l0=Math.min(P.almanac[0]+10,P.farmhand[0]+4),bx=P.brentPath||P.brent[0]+6,by=P.brent[1];if(P.brentPath)flat(P.brent[0]+6,by,bx-P.brent[0],5);up(bx,by,6,L-by+1);
 flat(l0,L,river-l0+2,7);flat(river+rw,L,bx+6-river-rw,7);pad(g,...P.pad);
 up(P.path-3,L+6,6,P.home[1]-L-6);flat(P.home[0]+29,P.home[1]-2,W,5);
 bridge(g,river-3,L,rw+6,7);
 // racks along the back of the homelab
 for(let x=river+rw+5;x<W;x+=8){R(g,x,hz+8,3,8,'#3a3560');R(g,x+1,hz+10,1,1,C.mint);R(g,x+1,hz+13,1,1,C.amber)}R(g,river+rw+3,hz+11,W,1,'#5a5290');
 // the hedge, with a gap wherever a path goes through
 const bush=(x,y,i)=>{const r=4+i%2;disc(g,x,y,r,day?'#1d5648':'#8fe6c4');disc(g,x,y,r-1,'#3f9d68');R(g,x-r+2,y-r+2,r,1,'#7fd08a');R(g,x-1+i%3,y+1,2,1,'#2a7552');if(i%4==1)R(g,x+1,y-1,2,2,mood.fl[i%3])};
 const row=[];for(let y=hz+9;y<F;y+=6)if(y<L-3||y>L+11)row.push([hedge,y]);for(let x=hedge;x<river-2;x+=6)if(Math.abs(x-P.path)>7)row.push([x,F]);row.forEach(([x,y],i)=>bush(x,y,i));
 P.flags.forEach(f=>flagpole(g,...f));
 const stand=[...shown.map(n=>[P[n][1],()=>building(g,n,P,m,m.live?0:n=='almanac'?7:n=='farmhand'&&m.pack?.2:.6)]),
  ...P.lamps.map(([x,y])=>[y,()=>{R(g,x,y-15,2,15,'#5e3826');R(g,x-2,y-20,6,6,C.bg);R(g,x-1,y-19,4,4,day?'#ffe08a':C.mint)}]),...P.trees.map(t=>[t[1],()=>tree(g,...t)])];
 stand.sort((a,b)=>a[0]-b[0]).forEach(q=>q[1]());
 c.drawImage(tint(s,mood.mul),0,0);
 // whatever is running gets its windows and a pool of light
 const amb=[255,190,95];for(const n of m.run)if(shown.includes(n))lights(c,n,...P[n],day);
 if(!day){P.lamps.forEach(([x,y])=>glow(c,x+1,y-16,18,16,[0,224,164],.55));for(const w of wet)R(c,...w,'rgba(60,255,200,.16)')}
 if(m.live)return cv;
 parked(c,P,0);if(on('farmhand')&&!m.walk)jarRide(c,...P.cart,0,1);
 const[ox,oy]=P.home,[hs,h]=layer(c);homestead(h,ox,oy,{on:m.lit,who:m.lit?(m.out?'claude':'me'):'',n:m.n,things:m.things});c.drawImage(m.lit?hs:tint(hs,NIGHT.off),0,0);
 if(m.lit)glow(c,ox-8,oy-14,62,34,amb,.3);
 if(m.hi!=null){const x=P.github[0]-16+m.hi*10,y=P.github[1]-22;for(const q of[[0,0,9,1],[0,10,9,1],[0,0,1,11],[8,0,1,11]])R(c,x+q[0],y+q[1],q[2],q[3],C.amber);glow(c,x+4,y+5,14,14,[255,225,120],.8)}
 if(m.out)phoneWalk(c,...P.out,5);
 if(m.ask){const[x,y]=P.farmhand;shade(c,x+27,y,14);claude(c,x+27,y,{ey:1})}
 if(!m.lit)elsewhere(c,...P.bubble,m.walk?4:1);
 if(m.walk){const[x,y]=P.helper;glow(c,x,y-9,34,24,amb,.45);jarRide(c,x,y,.2)}
 return cv}
