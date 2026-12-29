// The cast. Each version is draw(c,x,y,t): stand it at x,y (feet or doorstep) and show it t seconds in.
const HEAD=sprite(JOSH.slice(0,13)),TORSO=sprite(JOSH.slice(13)),fr=(t,n,per)=>Math.floor((t%per)/per*n),ph=(t,per)=>(t%per)/per,clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),shade=(c,x,y,w)=>R(c,x-w/2,y-1,w,2,'rgba(10,6,20,.35)');
function josh(c,x,y,o={}){const b=o.bob||0,[a,la,d,lb]=o.legs||[0,0,0,0],k=o.back?['J','j']:['j','J'];
 R(c,x-5+a,y-4-la,4,3,PAL[k[0]]);R(c,x-5+a,y-1-la,4,1,PAL.N);R(c,x+d,y-4-lb,4,3,PAL[k[1]]);R(c,x+d,y-1-lb,4,1,PAL.N);
 put(c,TORSO,x,y-4-b);if(o.arm){R(c,x-8,y-10-b+o.arm,3,4,PAL.H);R(c,x-8,y-6-b+o.arm,3,2,PAL.S);R(c,x+5,y-10-b-o.arm,3,4,PAL.H);R(c,x+5,y-6-b-o.arm,3,2,PAL.S)}
 put(c,HEAD,x+(o.hx||0),y-11-b-(o.hy||0))}
const STEP=[{legs:[-2,0,2,0],arm:1},{legs:[1,0,-1,2],bob:1},{legs:[-2,0,2,0],arm:-1,back:1},{legs:[1,2,-1,0],bob:1,back:1}];
const BODY=sprite(["..OOOOOOOOOOOO..","..OOOOOOOOOOOO..","..OOOOOOOOOOOO..","OOOOOOOOOOOOOOOO","OOOOOOOOOOOOOOOO","..OOOOOOOOOOOO..","..oooooooooooo.."]);
function claude(c,x,y,o={}){const h=o.hop||0,L=o.legs===1?[2,4,11,13]:o.legs===2?[4,6,9,11]:[3,5,10,12];for(const l of L)R(c,x-8+l,y-2-h,1,2,PAL.O);put(c,BODY,x+(o.lean||0),y-2-h);
 const e=(o.eye||0)+(o.lean||0),ey=y-7-h+(o.ey||0);for(const q of[-4,3])o.blink?R(c,x+q+e,ey+1,1,1,PAL.X):R(c,x+q+e,ey,1,2,PAL.X)}
const CART=sprite(["....AAAAAAAAAAAAAA....","..PPPPPPPPPPPPPPPPPP..",".PPWWPPWWPPWWPPWWPPPP.",".aaaaaaaaaaaaaaaaaaaa.","..a..............a....","..a..............a....","..a..............a....","..a..............a....","..hHHHHHHHHHHHHHHh....","..hHHHAHHHHHHAHHHh....","..hHHHHHHHHHHHHHHhaaaa","...hhhhhhhhhhhhhh....."]);
function wheel(c,x,y,a){for(let k=0;k<20;k++){const n=k/20*6.283;R(c,x+Math.cos(n)*2.7,y+Math.sin(n)*2.7,1,1,PAL.A)}for(const q of[0,1.57]){for(const r of[-1.6,-.8,0,.8,1.6])R(c,x+Math.cos(a+q)*r,y+Math.sin(a+q)*r,1,1,q?PAL.a:PAL.A)}}
function cart(c,x,y,t,b=0,inside){if(inside){R(c,x-7,y-14-b,12,7,PAL.O);const w=ph(t,3)>.94;for(const e of[-4,2])R(c,x+e,y-12-b+(w?1:0),1,w?1:2,PAL.X)}put(c,CART,x,y-4-b);wheel(c,x-7,y-3,t*7);wheel(c,x+4,y-3,t*7)}
const paper=(c,x,y,closed,w=10)=>{const l=Math.round(x-w/2);if(!closed){c.drawImage(S.issue,l,y,w,9);return}R(c,l,y,w,9,PAL.X);R(c,l+1,y+1,w-2,7,C.muted);if(w>7){R(c,l+2,y+2,w-5,1,C.edge);R(c,l+w-7,y+3,6,5,C.mint);R(c,l+w-6,y+5,1,1,PAL.W);R(c,l+w-5,y+6,1,1,PAL.W);R(c,l+w-4,y+5,1,1,PAL.W);R(c,l+w-3,y+4,1,1,PAL.W)}};
const board=(c,dx=0)=>{R(c,0,0,56,44,'#5a4a94');for(let y=5;y<44;y+=6)R(c,0,y,56,1,'#42357a');R(c,6+dx,5,44,34,C.bg);R(c,7+dx,6,42,32,PAL.a);R(c,7+dx,6,42,1,'#d3a144');for(let i=0;i<14;i++)R(c,10+dx+(i*17)%37,10+(i*11)%26,1,1,'#9a7020')};
const big=(c,s,x,y,n)=>{c.imageSmoothingEnabled=false;c.drawImage(s,Math.round(x-s.width*n/2),Math.round(y-s.height*n/2),s.width*n,s.height*n)};
const box=(c,x,y)=>{R(c,x,y-8,9,8,C.bg);R(c,x+1,y-7,7,6,'#d9a066');R(c,x+4,y-7,1,6,'#ecc794')};
function tower(c,x,y,ang,col){const l=document.createElement('canvas');l.width=c.canvas.width;l.height=c.canvas.height;const q=l.getContext('2d');BUILDINGS.almanac.draw(q,x,y,0);q.clearRect(x-3,0,40,y-34);c.drawImage(l,0,0);
 for(let i=0;i<12;i++){const w=Math.round(Math.sqrt(144-(11-i)**2));R(c,x-w-1,y-46+i,w*2+2,1,C.bg)}
 for(let i=0;i<12;i++){const w=Math.round(Math.sqrt(144-(11-i)**2));R(c,x-w,y-46+i,w*2,1,i<4?'#a7ffe6':C.mint)}R(c,x-3,y-46,5,12,C.bg);
 for(let r=0;r<13;r++)R(c,x-2+Math.cos(ang)*r,y-39-Math.sin(ang)*r,4,3,r>10?col||C.amber:C.ink)}
const ex=(c,x,y,a=1)=>{for(let j=0;j<5;j++){R(c,x+j,y+j,1,1,`rgba(255,90,106,${a})`);R(c,x+4-j,y+j,1,1,`rgba(255,90,106,${a})`)}};
function desk(c,x,y,t,o={}){put(c,TORSO,x-6,y-9);put(c,HEAD,x-6+(o.hx||0),y-16-(o.hy||0));
 R(c,x-21,y-11,42,4,C.bg);R(c,x-20,y-11,40,3,'#c98a5a');R(c,x-20,y-8,40,1,'#8a5638');R(c,x-19,y-7,3,7,'#8a5638');R(c,x+16,y-7,3,7,'#8a5638');
 R(c,x+3,y-25,17,13,C.bg);R(c,x+4,y-24,15,10,C.plumD);for(let i=0;i<3;i++)R(c,x+6,y-22+i*3,o.screen===false?7-i:4+((Math.floor(t*3)+i*3)%8),1,[C.mint,C.mag,C.amber][i]);R(c,x+9,y-12,5,1,C.muted);
 const k=o.type?Math.floor(t*8)%2:0;if(!o.lh)R(c,x-11,y-12-k,3,2,PAL.S);if(!o.rh)R(c,x-3,y-13+k,3,2,PAL.S);if(!o.mug){R(c,x-19,y-16,4,5,C.pickle);R(c,x-19,y-17,4,1,C.lid)}}
const phone=(c,x,y,t)=>{R(c,x,y,5,8,C.bg);R(c,x+1,y+1,3,6,'#a7ffe6');if(t!=null)for(let i=0;i<2;i++)R(c,x+1,y+1+((i*3+Math.floor(t*4))%6),3,1,'#4fa8b0')},shine=(c,x,y)=>glow(c,x,y,18,16,[90,230,210],.6);
function home(c,x,y,on,sit){const l=document.createElement('canvas');l.width=c.canvas.width;l.height=c.canvas.height;const q=l.getContext('2d');house(q,x,y,on,4,sit);if(!on){q.globalCompositeOperation='source-atop';q.fillStyle='rgba(22,14,60,.45)';q.fillRect(0,0,l.width,l.height)}c.drawImage(l,0,0)}
// farmhand, built up to hh pixels from the ground. Its window stays dark until it is done.
function part(c,x,y,hh,t,lit){const l=document.createElement('canvas');l.width=c.canvas.width;l.height=c.canvas.height;const q=l.getContext('2d');BUILDINGS.farmhand.draw(q,x,y,t,{farmhand:1});if(!lit){R(q,x-12,y-15,6,6,'#2a2450')}if(hh<60)q.clearRect(0,0,l.width,y-hh);c.drawImage(l,0,0);if(lit)glow(c,x-9,y-12,20,18,[255,190,95],.6)}
const frame=(c,x,y)=>BUILDINGS.farmhand.draw(c,x,y,0,{farmhand:0}),half=(c,x,y)=>{frame(c,x,y);part(c,x,y,9,0)};
function hammer(c,x,y,t,on){shade(c,x,y,16);put(c,S.josh0,x,y);const up=on&&fr(t,2,.36)===0,hx=x-9,hy=y-9;R(c,hx,hy,3,3,PAL.S);if(up){R(c,hx,hy-7,2,7,'#8a5638');R(c,hx-2,hy-10,6,4,C.bg);R(c,hx-1,hy-9,4,2,C.ink)}else{R(c,hx-5,hy,6,2,'#8a5638');R(c,hx-8,hy-2,4,6,C.bg);R(c,hx-7,hy-1,2,4,C.ink);if(on){R(c,hx-11,hy-3,1,1,C.amber);R(c,hx-11,hy+4,1,1,C.amber)}}}
const OK=sprite(["....X...XX.","XXX.X.X...X","X.X.XX...X.","X.X.X.X....","XXX.X.X..X."]);
const ask=(c,x,y)=>{R(c,x-8,y-10,17,11,C.bg);R(c,x-7,y-9,15,9,C.ink);R(c,x-1,y+1,3,2,C.bg);R(c,x,y,1,2,C.ink);c.drawImage(OK,x-5,y-7)};
const CAST=[
['Me',[
 ['me-walk','Walking','To the forge and back.',{go:22},
  ['Shuffle',(c,x,y,t)=>{shade(c,x,y,16);put(c,fr(t,2,.29)?S.josh1:S.josh2,x,y)}],
  ['Stride',(c,x,y,t)=>{shade(c,x,y,16);josh(c,x,y,STEP[fr(t,4,.62)])}],
  ['Bounce',(c,x,y,t)=>{const p=ph(t,.42),h=Math.round(Math.sin(p*Math.PI)*3),o=fr(t,2,.84);shade(c,x,y,16-h*2);josh(c,x,y-(h>1?1:0),{bob:h>1?h-1:0,hy:p<.15?-1:0,legs:h>1?(o?[-1,1,1,0]:[-1,0,1,1]):[-1,0,1,0],arm:o?1:-1,back:o})}]],
 ['me-desk','At my desk','Whenever I am home.',{room:1},
  ['Sits still',(c,x,y,t)=>desk(c,x,y,0,{screen:false})],
  ['Types',(c,x,y,t)=>desk(c,x,y,t,{type:1,hy:fr(t,2,.9)?0:-1})],
  ['Types, thinks, sips',(c,x,y,t)=>{const p=t%7;if(p<3)desk(c,x,y,t,{type:1});else if(p<4.8){desk(c,x,y,0,{screen:false,rh:1,hx:-1,hy:0});R(c,x-4,y-17,3,3,PAL.S);R(c,x-3,y-14,3,3,PAL.H)}else{const u=p>5.1&&p<6.6;desk(c,x,y,0,{screen:false,lh:1,mug:1,hy:u?1:0});const my=u?y-22:y-16;R(c,x-15,my,5,5,C.pickle);R(c,x-15,my-1,5,1,C.lid);R(c,x-14,my+4,3,2,PAL.S)}}]],
 ['me-phone','Out, on my phone','Nov 11. Still working, just not at the desk.',{night:1},
  ['Holds it up',(c,x,y,t)=>{shade(c,x,y,16);put(c,S.josh0,x,y);phone(c,x+6,y-12);shine(c,x+8,y-8)}],
  ['Scrolls',(c,x,y,t)=>{shine(c,x,y-9);shade(c,x,y,16);josh(c,x,y,{hy:-1});phone(c,x-2,y-10,t);R(c,x-4,y-6,2,3,PAL.S);R(c,x+3,y-6-fr(t,2,.5),2,3,PAL.S)}],
  ['Walks and scrolls',(c,x,y,t)=>{shine(c,x,y-9);shade(c,x,y,16);const s=STEP[fr(t,4,.95)];josh(c,x,y,{...s,arm:0,hy:-1});const b=s.bob||0;phone(c,x-2,y-10-b,t);R(c,x-4,y-6-b,2,3,PAL.S);R(c,x+3,y-6-b,2,3,PAL.S)},{go:14}]],
 ['me-leave','Leaving the house','When it goes quiet.',{night:1,H:54},
  ['Fades to dark',(c,x,y,t)=>{const p=t%4.5;home(c,x-6,y,p<3,p<3);if(p>=2&&p<3){const l=document.createElement('canvas');l.width=c.canvas.width;l.height=c.canvas.height;const q=l.getContext('2d');home(q,x-6,y,false,false);for(let j=0;j<l.height;j++)for(let i=0;i<l.width;i++)if(p-2<=B4(i,j))q.clearRect(i,j,1,1);c.drawImage(l,0,0)}}],
  ['Lights go out in turn',(c,x,y,t)=>{const p=t%5;home(c,x-6,y,p<3.4,p<1.3);if(p>=2.2&&p<3.4){R(c,x-10,y-19,11,7,'#1a1430')}}],
  ['Walks out, then dark',(c,x,y,t)=>{const p=t%5.5,w=p-1.6;home(c,x-6,y,p<2.3,p<1.2);if(w>0){josh(c,x+15+w*11,y,STEP[fr(t,4,.62)])}}]],
]],
['Claude',[
 ['claude-travel','How Claude travels','To the forge and back.',{go:22},
  ['Pulls the carriage',(c,x,y,t)=>{shade(c,x-1,y,46);carrier(c,'model',x-2,y,1,t,null,true)}],
  ['Pulls, wheels turn',(c,x,y,t)=>{shade(c,x-1,y,46);const b=ph(t,.8)<.16?1:0;cart(c,x-13,y,t,b);claude(c,x+13,y,{legs:fr(t,2,.25)+1})}],
  ['Rides inside',(c,x,y,t)=>{shade(c,x,y,24);const b=ph(t,.6)<.2?1:0;cart(c,x,y,t,b,true);const s=Math.round(Math.sin(t*5));R(c,x+11,y-9-b,1,3,PAL.a);R(c,x+10+s,y-6-b,3,3,PAL.A);glow(c,x+11+s,y-5,9,8,[255,207,77],.6)}]],
 ['claude-walk','On foot','If there is no carriage. The story does not use this yet.',{go:18,fresh:1},
  ['Shuffle',(c,x,y,t)=>{shade(c,x,y,14);put(c,fr(t,2,.29)?S.claude1:S.claude0,x,y-fr(t,2,.29))}],
  ['Hop',(c,x,y,t)=>{const h=Math.round(Math.sin(ph(t,.5)*Math.PI)*5);shade(c,x,y,14-h);claude(c,x,y,{hop:h,legs:h>2?2:0,ey:h>2?-1:0})}],
  ['Scurry',(c,x,y,t)=>{shade(c,x,y,14);claude(c,x,y,{legs:fr(t,2,.14)+1,lean:1,eye:1,hop:fr(t,2,.28)?0:0});if(fr(t,3,.42)<2){R(c,x-12-fr(t,3,.42)*2,y-2-fr(t,3,.42),2,2,'rgba(255,220,240,.55)')}}]],
 ['claude-look','Looking into an issue','Before it says "found it" or "nothing to build".',{},
  ['Stands there',(c,x,y,t)=>{shade(c,x-6,y,14);put(c,S.claude0,x-6,y);put(c,S.issue,x+13,y-2)}],
  ['Reads, side to side',(c,x,y,t)=>{shade(c,x-6,y,14);const e=[0,1,2,2,1,0][fr(t,6,1.8)];claude(c,x-6,y,{eye:e,blink:ph(t,3.1)>.95});put(c,S.issue,x+13,y-2);R(c,x+9,y-9+fr(t,3,5.4)*2,1+e*3,1,C.mint)}],
  ['Thinks, then gets it',(c,x,y,t)=>{const p=t%4;const got=p>2.9;shade(c,x-6,y,14);claude(c,x-6,y,{hop:got&&p<3.2?3:0,ey:got?0:-1,eye:got?0:1});put(c,S.issue,x+13,y-2);if(!got)for(let i=0;i<Math.min(3,1+Math.floor(p/.6));i++)R(c,x-11+i*5,y-16,2,2,C.ink);else{R(c,x-7,y-22,3,6,C.amber);R(c,x-7,y-15,3,2,C.amber)}}]],
]],
['Plain code',[
 ['code-who','What plain code looks like','almanac sends it. No model in there, so it does the same thing every time.',{go:20},
  ['Pickle jar',(c,x,y,t)=>{shade(c,x,y,14);const f=fr(t,2,.29);put(c,S.jar,x,y-f);put(c,S.issue,x,y-16-f)}],
  ['Wind-up jar',(c,x,y,t)=>{shade(c,x,y,14);const k=[4,3,1,3][fr(t,4,.8)];R(c,x-10,y-8,4,1,PAL.v);R(c,x-10,y-8-k,2,k*2+1,C.amber);put(c,S.jar,x,y);put(c,S.issue,x,y-16)},{go:20,tick:.2}],
  ['Cart on rails, no face',(c,x,y,t)=>{for(let i=-1;i<9;i++)R(c,i*8-(t*20)%8,y,3,3,'#8a5638');R(c,0,y-1,56,1,C.muted);const b=ph(t,.7)<.12?1:0;R(c,x-11,y-13-b,22,10,C.bg);R(c,x-10,y-12-b,20,8,C.plumL);R(c,x-10,y-12-b,20,2,C.muted);R(c,x-7,y-8-b,2,2,fr(t,2,1)?C.mint:C.pickleD);R(c,x-3,y-8-b,9,1,C.plumD);R(c,x-3,y-6-b,6,1,C.plumD);wheel(c,x-6,y-4,t*7);wheel(c,x+6,y-4,t*7);put(c,S.issue,x,y-13-b)}]],
]],
['At the forge',[
 ['issue-open','An issue goes up','When almanac files one.',{bg:board},
  ['Just appears',(c,x,y,t)=>{if(t%3>.8)paper(c,22,14)}],
  ['Flies in, gets pinned',(c,x,y,t)=>{const p=t%3,q=clamp((p-.4)/.6),e=1-(1-q)*(1-q);if(p<.4)return;const w=p>1&&p<1.6?Math.round(Math.sin((p-1)*20)*(1.6-p)*2):0;paper(c,50-28*e+w,40-26*e-Math.sin(q*3.14)*6);if(p>1){R(c,21,12,3,3,PAL.R);R(c,21,12,1,1,PAL.W)}}],
  ['Slaps on',(c,x,y,t)=>{const p=t%3;if(p<.6)return;const n=p<.7?3:p<.8?2:1;if(p>.8&&p<.95)for(const[a,b]of[[-9,-7],[9,-7],[-9,7],[9,7]])R(c,22+a-1,18+b-1,2,2,PAL.W);n>1?big(c,S.issue,22,18,n):paper(c,22,14)},{bg:(c,t)=>board(c,t%3>.8&&t%3<.9?1:0)}]],
 ['issue-close','An issue gets closed','Only I do this one.',{bg:board},
  ['Changes color',(c,x,y,t)=>paper(c,22,14,t%3>1.2)],
  ['Check gets stamped on',(c,x,y,t)=>{const p=t%3;paper(c,22,14,p>1.3);if(p>1.05&&p<1.3)big(c,S.check,24,19,p<1.13?3:p<1.21?2:1)},{bg:(c,t)=>board(c,t%3>1.3&&t%3<1.4?1:0)}],
  ['Flips over',(c,x,y,t)=>{const q=clamp((t%3-1)/.5);paper(c,22,14,q>.5,Math.max(1,Math.round(10*Math.abs(1-2*q))))}]],
]],
['The buildings',[
 ['almanac-notice','almanac notices something','Right before it sends an issue.',{H:72,night:1},
  ['Dotted line',(c,x,y,t)=>{BUILDINGS.almanac.draw(c,x-8,y,0);const p=t%3;if(p>.8&&p<2.4)for(let k=0;k<26;k++)if((k+Math.floor(t*14))%4<2)R(c,x+4+k*1.3,y-48-Math.sin(k/25*2)*10,2,2,C.amber)}],
  ['Telescope finds it',(c,x,y,t)=>{const p=t%4,a=p<2?.9+Math.sin(p*3)*.6:.62;tower(c,x-8,y,a,p>2&&p<3.6?PAL.R:C.amber);if(p>2&&p<3.6){const h=p<2.15?2:0;R(c,x+11,y-65-h,3,8,C.amber);R(c,x+11,y-55-h,3,3,C.amber)}}],
  ['Searchlight',(c,x,y,t)=>{const p=t%4,f=p>2.2&&p<3.7,a=f?.45:.45+Math.sin(p*2.85)*.55;const X=x-10,Y=y-39;for(let r=13;r<46;r++){const w=r*.2;for(let k=-w;k<w;k++){const q=X+Math.cos(a)*r-Math.sin(a)*k,z=Y-Math.sin(a)*r-Math.cos(a)*k;if((Math.round(q)+Math.round(z))%2==0)R(c,q,z,1,1,f?'rgba(255,92,200,.75)':'rgba(255,224,138,.5)')}}tower(c,x-8,y,a,f?C.mag:C.amber)}]],
 ['brent-fail','Brent has trouble','Seven calls fail.',{H:56},
  ['X marks on the sign',(c,x,y,t)=>{BUILDINGS.brent.draw(c,x,y,0);const n=Math.min(7,Math.floor((t%4)*3));R(c,x-22,y-30,44,8,C.bg);for(let k=0;k<n;k++)ex(c,x-20+k*6,y-29)}],
  ['X marks puff out',(c,x,y,t)=>{BUILDINGS.brent.draw(c,x,y,t);for(let k=0;k<3;k++){const p=ph(t+k*.7,2.1);c.globalAlpha=Math.min(1,2-p*2);put(c,S.fail,x+Math.sin(p*5+k*2)*9,y-26-p*20)}c.globalAlpha=1}],
  ['Shakes, lights flicker',(c,x,y,t)=>{const p=t%2.4,b=p<1,s=b?(Math.floor(t*16)%2?1:-1):0;BUILDINGS.brent.draw(c,x+s,y,b?t*3:0);if(b&&Math.floor(t*9)%3)R(c,x-13+s,y-17,9,9,'#2a1020');if(b)put(c,S.fail,x,y-32-Math.min(4,Math.floor(p*20)))}]],
 ['farmhand-build','I build farmhand','Dec 6. It was half built until then.',{H:62,fresh:1},
  ['Goes up row by row',(c,x,y,t)=>{const p=t%6,h=9+clamp((p-.6)/3.4)*37,X=x-8;if(h<24)frame(c,X,y);part(c,X,y,p>4?99:h,t,p>4.2);hammer(c,x+20,y,t,p>.6&&p<4)}],
  ['Walls, roof, light',(c,x,y,t)=>{const p=t%6,X=x-8;if(p<1.6)half(c,X,y);else part(c,X,y,p<3?22:99,t,p>4.2);for(const s of[1.6,3])if(p>s&&p<s+.25)for(const q of[-22,20])R(c,X+q,y-(s>2?30:12),3,3,'rgba(255,240,210,.8)');hammer(c,x+20,y,t,p>.4&&p<3)}],
  ['Dust cloud, then done',(c,x,y,t)=>{const p=t%6,X=x-8,b=p>1&&p<3.6;if(p<2)half(c,X,y);else part(c,X,y,99,t,p>4.2);if(!b)hammer(c,x+20,y,t,0);if(p>.8&&p<4){const g=p<1.2?(p-.8)/.4:p>3.6?(4-p)/.4:1;for(let k=0;k<11;k++){const a=k*.57+Math.floor(t*7)*.9,r=(8+k%3*2)*g,q=X+4+Math.cos(a)*20*g,z=y-15+Math.sin(a*1.3)*13*g;for(let j=-r;j<r;j++){const w=Math.sqrt(r*r-j*j);R(c,q-w,z+j,w*2,1,k%2?'#d9c4d8':'#f0e2ee')}}if(b){const f=fr(t,2,.36);R(c,X+(f?-20:22),y-34,2,7,'#8a5638');R(c,X+(f?-22:20),y-37,6,4,C.ink)}}}]],
 ['farmhand-ask','farmhand needs my ok','In the quiet. I am not there, so nothing happens.',{H:62,night:1,fresh:1},
  ['Just a bubble',(c,x,y,t)=>{half(c,x,y);if(t%2.4>.8)ask(c,x,y-28)}],
  ['Claude waits outside',(c,x,y,t)=>{const p=t%5,e=p<1.4?0:p<2.4?1:p<3.4?-1:0;half(c,x-8,y);shade(c,x+18,y,14);claude(c,x+18,y,{eye:e,hop:p<.6?Math.round(Math.abs(Math.sin(p*10))*3):0,blink:p>4.6});if(p<1.6)ask(c,x+17,y-14)}],
  ['Light tries to come on',(c,x,y,t)=>{const p=t%4,on=p>1&&p<1.9&&Math.floor(p*12)%3>0;half(c,x,y);R(c,x-1,y-20,2,4,'#5e3826');R(c,x-3,y-16,6,6,C.bg);R(c,x-2,y-15,4,4,on?C.amber:'#4a3f6a');if(on)glow(c,x,y-13,20,16,[255,190,95],.7);if(p>2.1&&p<3.7)ask(c,x,y-28)}]],
 ['farmhand-pack','farmhand packs up','It is moving in with mill.',{H:56},
  ['Boxes outside',(c,x,y,t)=>{BUILDINGS.farmhand.draw(c,x-8,y,t,{farmhand:1});box(c,x+11,y);box(c,x+19,y);box(c,x+15,y-7)}],
  ['Moving sign',(c,x,y,t)=>{BUILDINGS.farmhand.draw(c,x-8,y,t,{farmhand:1});box(c,x+11,y);R(c,x+22,y-20,2,20,PAL.a);R(c,x+12,y-26,16,10,C.bg);R(c,x+13,y-25,14,8,C.amber);const s=fr(t,2,.8);R(c,x+17-s,y-22,7,2,C.bg);R(c,x+16-s,y-23,2,4,C.bg);R(c,x+15-s,y-22,1,2,C.bg)}],
  ['Loads a cart',(c,x,y,t)=>{const p=t%6;BUILDINGS.farmhand.draw(c,x-10,y,t,{farmhand:1});const o=p>4.4?(p-4.4)*22:0,n=Math.min(3,Math.floor(p/1.2)),q=(p%1.2)/1.2,X=x+17+o,S1=[[-9,-7],[0,-7],[-5,-14]];R(c,X-11,y-8,22,5,C.bg);R(c,X-10,y-7,20,3,PAL.H);wheel(c,X-6,y-3,o/3);wheel(c,X+6,y-3,o/3);for(let k=0;k<n;k++)box(c,X+S1[k][0],y+S1[k][1]);if(n<3){const e=clamp((q-.3)/.6);box(c,x-6+(X+S1[n][0]-x+6)*e,y+S1[n][1]*e-Math.sin(e*3.14)*12)}}]],
 ['mill-turn','mill turns','Once it is here.',{H:74},
  ['Stands still',(c,x,y,t)=>BUILDINGS.mill.draw(c,x,y,1)],
  ['Turns slowly',(c,x,y,t)=>BUILDINGS.mill.draw(c,x,y,1+t*2.2)],
  ['Turns only when it has work',(c,x,y,t)=>{const p=t%6,w=p<3.6,a=Math.floor(t/6)*3.6+Math.min(p,3.6);BUILDINGS.mill.draw(c,x,y,1+a*7);if(!w)R(c,x-4,y-26,9,9,'#2a2450');else for(let k=0;k<3;k++){const q=ph(t+k*.4,1.2);R(c,x+11+q*9,y-4-q*7,2,2,`rgba(255,240,210,${1-q})`)}}]],
]]];
