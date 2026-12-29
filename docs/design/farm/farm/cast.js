// The cast, round 2. Each version is draw(c,x,y,t): stand it at x,y (feet or doorstep) and show it t seconds in.
// Round 1, with the versions that weren't picked, is in this file's git history.
const HEAD=sprite(JOSH.slice(0,13)),TORSO=sprite(JOSH.slice(13)),fr=(t,n,per)=>Math.floor((t%per)/per*n),ph=(t,per)=>(t%per)/per,clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),shade=(c,x,y,w)=>R(c,x-w/2,y-1,w,2,'rgba(10,6,20,.35)');
// My body with an arm lifted off it: L, R or B(oth). Draw the lifted arm yourself, or it shows twice.
const BARE=["..HHhhBBBBhhHH..",".HHHHhWhhWhHHHH.","..HHHHWHHWHHHH..","...HHHWHHWHHH...","...HHHHHHHHHH...","...HhhhhhhhhH...","...HHHHHHHHHH..."],FULL=JOSH.slice(13).map(r=>r.padEnd(16,'.'));
const mix=(l,r)=>sprite(FULL.map((_,i)=>l[i].slice(0,8)+r[i].slice(8))),FREE={L:mix(BARE,FULL),R:mix(FULL,BARE),B:mix(BARE,BARE)};
function josh(c,x,y,o={}){const b=o.bob||0,[a,la,d,lb]=o.legs||[0,0,0,0],k=o.back?['J','j']:['j','J'];
 R(c,x-5+a,y-4-la,4,3,PAL[k[0]]);R(c,x-5+a,y-1-la,4,1,PAL.N);R(c,x+d,y-4-lb,4,3,PAL[k[1]]);R(c,x+d,y-1-lb,4,1,PAL.N);
 put(c,FREE[o.free]||TORSO,x,y-4-b);put(c,HEAD,x+(o.hx||0),y-11-b-(o.hy||0))}
const STEP=[{legs:[-2,0,2,0]},{legs:[1,0,-1,2],bob:1},{legs:[-2,0,2,0],back:1},{legs:[1,2,-1,0],bob:1,back:1}];
const BODY=sprite(["..OOOOOOOOOOOO..","..OOOOOOOOOOOO..","..OOOOOOOOOOOO..","OOOOOOOOOOOOOOOO","OOOOOOOOOOOOOOOO","..OOOOOOOOOOOO..","..oooooooooooo.."]);
function claude(c,x,y,o={}){const h=o.hop||0,L=o.legs===1?[2,4,11,13]:o.legs===2?[4,6,9,11]:[3,5,10,12];for(const l of L)R(c,x-8+l,y-2-h,1,2,PAL.O);put(c,BODY,x+(o.lean||0),y-2-h);
 const e=(o.eye||0)+(o.lean||0),ey=y-7-h+(o.ey||0);for(const q of[-4,3])o.blink?R(c,x+q+e,ey+1,1,1,PAL.X):R(c,x+q+e,ey,1,2,PAL.X)}
function wheel(c,x,y,a){for(let k=0;k<20;k++){const n=k/20*6.283;R(c,x+Math.cos(n)*2.7,y+Math.sin(n)*2.7,1,1,PAL.A)}for(const q of[0,1.57]){for(const r of[-1.6,-.8,0,.8,1.6])R(c,x+Math.cos(a+q)*r,y+Math.sin(a+q)*r,1,1,q?PAL.a:PAL.A)}}
const paper=(c,x,y,closed,w=10)=>{const l=Math.round(x-w/2);if(!closed){c.drawImage(S.issue,l,y,w,9);return}R(c,l,y,w,9,PAL.X);R(c,l+1,y+1,w-2,7,C.muted);if(w>7){R(c,l+2,y+2,w-5,1,C.edge);R(c,l+w-7,y+3,6,5,C.mint);R(c,l+w-6,y+5,1,1,PAL.W);R(c,l+w-5,y+6,1,1,PAL.W);R(c,l+w-4,y+5,1,1,PAL.W);R(c,l+w-3,y+4,1,1,PAL.W)}};
const board=(c,dx=0)=>{R(c,0,0,56,44,'#5a4a94');for(let y=5;y<44;y+=6)R(c,0,y,56,1,'#42357a');R(c,6+dx,5,44,34,C.bg);R(c,7+dx,6,42,32,PAL.a);R(c,7+dx,6,42,1,'#d3a144');for(let i=0;i<14;i++)R(c,10+dx+(i*17)%37,10+(i*11)%26,1,1,'#9a7020')};
const big=(c,s,x,y,n)=>{c.imageSmoothingEnabled=false;c.drawImage(s,Math.round(x-s.width*n/2),Math.round(y-s.height*n/2),s.width*n,s.height*n)};
const disc=(c,x,y,r,col)=>{for(let j=-r;j<=r;j++){const w=Math.round(Math.sqrt(r*r-j*j));R(c,x-w,y+j,w*2+1,1,col)}};
function spokes(c,x,y,r,a,rim=PAL.a){for(let k=0;k<44;k++){const n=k/44*6.283;R(c,x+Math.cos(n)*r,y+Math.sin(n)*r,1,1,rim)}for(let q=0;q<3;q++)for(let k=-r+1;k<r;k++)R(c,x+Math.cos(a+q*1.05)*k,y+Math.sin(a+q*1.05)*k,1,1,PAL.H)}
// The terminal on my desk: Claude Code in the corner, code scrolling by, a cursor.
function term(c,x,y,t,on){R(c,x,y,19,15,C.bg);R(c,x+1,y+1,17,13,C.plumL);R(c,x+2,y+2,15,11,'#07110f');R(c,x+7,y+15,5,2,C.muted);
 R(c,x+3,y+3,5,2,C.clay);R(c,x+4,y+3,1,1,C.bg);R(c,x+6,y+3,1,1,C.bg);R(c,x+3,y+5,1,1,C.clay);R(c,x+7,y+5,1,1,C.clay);R(c,x+10,y+4,5,1,C.muted);
 const n=on?Math.floor(t*2.5):4;for(let i=0;i<2;i++){const k=n+i;R(c,x+3+(k*7)%4,y+7+i*2,3+(k*5)%6,1,k%5===2?C.mag:C.mint);if(k%3)R(c,x+13,y+7+i*2,2,1,'#0f8a68')}
 R(c,x+3,y+11,1,1,C.amber);const w=on?Math.floor(t*6)%8:0;R(c,x+5,y+11,w,1,C.ink);if(on||t%1>.5)R(c,x+5+w,y+11,1,1,C.mint)}
// me is 'type', 'think', or null when I'm up. up is where I'm walking: behind the desk or in front of it.
function desk(c,x,y,t,me,up){if(up&&up.y<y)josh(c,up.x,up.y,STEP[fr(t,4,.62)]);
 if(me){R(c,x-13,y-9,14,2,C.plumL);R(c,x-7,y-7,2,5,C.muted);R(c,x-10,y-2,8,1,C.muted);R(c,x-11,y-9,4,7,PAL.J);R(c,x-5,y-9,4,7,PAL.J);R(c,x-11,y-2,4,2,PAL.N);R(c,x-5,y-2,4,2,PAL.N);
  put(c,FREE.B,x-6,y-9);put(c,HEAD,x-6+(me==='think'?1:0),y-16+(me==='type'&&fr(t,2,.9)?1:0))}
 R(c,x-21,y-11,42,4,C.bg);R(c,x-20,y-11,40,3,'#c98a5a');R(c,x-20,y-8,40,1,'#8a5638');R(c,x-19,y-7,3,7,'#8a5638');R(c,x+16,y-7,3,7,'#8a5638');
 term(c,x+2,y-28,t,me==='type');R(c,x-19,y-16,4,5,C.pickle);R(c,x-19,y-17,4,1,C.lid);
 if(me){const k=me==='type'?Math.floor(t*8)%2:0;R(c,x-13,y-14,3,3,PAL.H);R(c,x-11,y-12-k,3,2,PAL.S);R(c,x-1,y-14,3,3,PAL.H);if(me==='think'){R(c,x-2,y-16,3,3,PAL.S);for(let i=0;i<1+fr(t,3,1.8);i++)R(c,x-12+i*5,y-33,2,2,C.edge)}else R(c,x-3,y-13+k,3,2,PAL.S)}
 if(up&&up.y>=y){shade(c,up.x,up.y,16);josh(c,up.x,up.y,STEP[fr(t,4,.62)])}}
// Loops of walking for a seconds, then standing for b.
const stopgo=(t,a,b)=>({go:t%(a+b)<a,d:Math.floor(t/(a+b))*a+Math.min(t%(a+b),a)}),shine=(c,x,y)=>glow(c,x,y,18,16,[90,230,210],.6);
const layer=c=>{const l=document.createElement('canvas');l.width=c.canvas.width;l.height=c.canvas.height;return[l,l.getContext('2d')]};
function home(c,x,y,on,sit){const[l,q]=layer(c);house(q,x,y,on,4,sit);if(!on){q.globalCompositeOperation='source-atop';q.fillStyle='rgba(22,14,60,.45)';q.fillRect(0,0,l.width,l.height)}c.drawImage(l,0,0)}
function dim(c,x,y,p){home(c,x,y,p<1,false);if(p<=0||p>=1)return;const[l,q]=layer(c);home(q,x,y,false,false);for(let j=0;j<l.height;j++)for(let i=0;i<l.width;i++)if(p<=B4(i,j))q.clearRect(i,j,1,1);c.drawImage(l,0,0)}
// Claude pulling something I ride in.
const pull=(c,x,y,t)=>{shade(c,x-1,y,48);claude(c,x+17,y,{legs:fr(t,2,.25)+1})},rein=(c,x0,y0,x1,y1)=>{for(let i=0;i<=12;i++)R(c,x0+(x1-x0)*i/12,y0+(y1-y0)*i/12+Math.sin(i/12*3.14)*2,1,1,PAL.a)};
const ride=(c,x,y)=>{put(c,FREE.B,x,y);put(c,HEAD,x,y-7);R(c,x-6,y-4,3,3,PAL.H);R(c,x+4,y-4,3,3,PAL.H);R(c,x-3,y-3,2,2,PAL.S);R(c,x+3,y-3,2,2,PAL.S)};
const tire=(c,x,y,t)=>{disc(c,x,y-3,2,C.bg);R(c,x+(fr(t,2,.3)?1:-1),y-3,1,1,C.amber)};
const jar=(c,x,y)=>{put(c,S.jar,x,y);put(c,S.issue,x,y-16)},mark=(c,x,y)=>{R(c,x,y,3,7,C.amber);R(c,x,y+8,3,3,C.amber)};
// One page of the almanac, 9 by 11. A bad one has a line in red.
const page=(c,x,y,bad)=>{R(c,x,y,9,11,C.bg);R(c,x+1,y+1,7,9,'#fff6e0');for(let i=0;i<4;i++)R(c,x+2,y+2+i*2,i%2?4:5,1,bad&&i===1?PAL.R:C.muted)};
// farmhand, built up to hh pixels from the ground. Its window stays dark until it is done.
function part(c,x,y,hh,t,lit){const l=document.createElement('canvas');l.width=c.canvas.width;l.height=c.canvas.height;const q=l.getContext('2d');BUILDINGS.farmhand.draw(q,x,y,t,{farmhand:1});if(!lit){R(q,x-12,y-15,6,6,'#2a2450')}if(hh<60)q.clearRect(0,0,l.width,y-hh);c.drawImage(l,0,0);if(lit)glow(c,x-9,y-12,20,18,[255,190,95],.6)}
const frame=(c,x,y)=>BUILDINGS.farmhand.draw(c,x,y,0,{farmhand:0}),half=(c,x,y)=>{frame(c,x,y);part(c,x,y,9,0)};
function hammer(c,x,y,t,on){shade(c,x,y,16);josh(c,x,y,{free:'L'});const up=on&&fr(t,2,.36)===0,hx=x-10,hy=y-10;R(c,x-8,y-11,3,4,PAL.H);R(c,hx,hy,3,3,PAL.S);if(up){R(c,hx,hy-7,2,7,'#8a5638');R(c,hx-2,hy-10,6,4,C.bg);R(c,hx-1,hy-9,4,2,C.ink)}else{R(c,hx-5,hy,6,2,'#8a5638');R(c,hx-8,hy-2,4,6,C.bg);R(c,hx-7,hy-1,2,4,C.ink);if(on){R(c,hx-11,hy-3,1,1,C.amber);R(c,hx-11,hy+4,1,1,C.amber)}}}
const OK=sprite(["....X...XX.","XXX.X.X...X","X.X.XX...X.","X.X.X.X....","XXX.X.X..X."]);
const ask=(c,x,y)=>{R(c,x-8,y-10,17,11,C.bg);R(c,x-7,y-9,15,9,C.ink);R(c,x-1,y+1,3,2,C.bg);R(c,x,y,1,2,C.ink);c.drawImage(OK,x-5,y-7)};
const scurry=(c,x,y,t)=>{shade(c,x,y,14);claude(c,x,y,{legs:fr(t,2,.14)+1,lean:1,eye:1,hop:fr(t,2,.28)?0:0});if(fr(t,3,.42)<2){R(c,x-12-fr(t,3,.42)*2,y-2-fr(t,3,.42),2,2,'rgba(255,220,240,.55)')}};
const CAST=[
['Pick one of each',[
 ['claude-pull','Claude carts me around','When I am driving: I say what to do, Claude does the pulling.',{go:22},
  ['Hay wagon',(c,x,y,t)=>{pull(c,x,y,t);const b=ph(t,.8)<.16?1:0;ride(c,x-12,y-12-b);R(c,x-24,y-14-b,8,4,C.amber);R(c,x-8,y-14-b,8,4,C.amber);R(c,x-22,y-15-b,4,1,PAL.a);R(c,x-6,y-15-b,4,1,PAL.a);R(c,x-26,y-11-b,28,6,C.bg);R(c,x-25,y-10-b,26,4,'#c98a5a');R(c,x-25,y-8-b,26,1,'#8a5638');R(c,x+1,y-7,8,1,'#8a5638');wheel(c,x-20,y-3,t*7);wheel(c,x-4,y-3,t*7);rein(c,x-7,y-15,x+9,y-9)}],
  ['Rickshaw',(c,x,y,t)=>{pull(c,x,y,t);const b=ph(t,.7)<.16?1:0;R(c,x-22,y-32-b,1,20,PAL.a);R(c,x-3,y-32-b,1,20,PAL.a);ride(c,x-12,y-10-b);R(c,x-25,y-34-b,26,1,C.bg);R(c,x-24,y-33-b,24,2,C.mag);for(let i=0;i<6;i++)R(c,x-24+i*4,y-31-b,2,1,C.amber);R(c,x-22,y-10-b,20,5,C.bg);R(c,x-21,y-9-b,18,3,C.plumL);R(c,x-3,y-8,12,1,PAL.a);spokes(c,x-12,y-6,5,t*4,C.amber)}],
  ['Little red wagon',(c,x,y,t)=>{pull(c,x,y,t);const b=ph(t,.6)<.16?1:0;ride(c,x-12,y-8-b);R(c,x-24,y-12-b,25,8,C.bg);R(c,x-23,y-11-b,23,6,'#e0344a');R(c,x-23,y-11-b,23,1,'#ff8a92');R(c,x-18,y-8-b,13,1,C.ink);for(let i=0;i<9;i++)R(c,x+i,y-6-i*.4,1,1,C.ink);tire(c,x-19,y,t);tire(c,x-5,y,t)}],
  ['My desk chair',(c,x,y,t)=>{pull(c,x,y,t);const b=ph(t,.5)<.16?1:0;glow(c,x-12,y-17,20,16,[90,230,210],.4);R(c,x-20,y-23-b,16,14,C.bg);R(c,x-19,y-22-b,14,12,C.plumL);ride(c,x-12,y-8-b);R(c,x-20,y-9-b,17,3,C.bg);R(c,x-19,y-8-b,15,1,C.plumL);R(c,x-12,y-6,2,3,C.muted);R(c,x-18,y-3,13,1,C.muted);for(const q of[-18,-12,-6])R(c,x+q,y-2,2,2,C.bg);R(c,x-16,y-13-b,9,5,C.bg);R(c,x-15,y-12-b,7,3,C.muted);R(c,x-12,y-11-b,1,1,C.mint);R(c,x-4,y-7,13,1,PAL.a)}]],
 ['claude-alone','Claude on its own','farmhand, on a timer, while I am away. Nobody riding.',{go:20},
  ['Scurries on foot',(c,x,y,t)=>scurry(c,x,y,t)],
  ['Scurries, with a wind-up key',(c,x,y,t)=>{const k=[4,3,1,3][fr(t,4,.8)];R(c,x-13,y-7,6,1,C.muted);R(c,x-14,y-7-k,2,k*2+1,C.amber);scurry(c,x,y,t)}],
  ['Rides in a pickle jar',(c,x,y,t)=>{shade(c,x,y,24);const b=ph(t,.6)<.16?1:0;R(c,x-11,y-22-b,22,18,C.bg);R(c,x-10,y-21-b,20,16,'#7fd6cc');R(c,x-9,y-20-b,1,12,'#d8fff8');claude(c,x,y-5-b,{eye:fr(t,2,2.6)});R(c,x-11,y-25-b,22,4,C.bg);R(c,x-10,y-24-b,20,2,C.lid);tire(c,x-6,y,t);tire(c,x+6,y,t)}]],
 ['code-who','What plain code looks like','almanac sends it with an issue. Always the pickle jar, moved along by a machine.',{go:20},
  ['Wind-up jar',(c,x,y,t)=>{shade(c,x,y,14);const k=[4,3,1,3][fr(t,4,.8)];R(c,x-10,y-8,4,1,PAL.v);R(c,x-10,y-8-k,2,k*2+1,C.amber);put(c,S.jar,x,y);put(c,S.issue,x,y-16)},{go:20,tick:.2}],
  ['Toy train',(c,x,y,t)=>{for(let i=-1;i<9;i++)R(c,i*8-(t*20)%8,y,3,3,'#8a5638');R(c,0,y-1,56,1,C.muted);jar(c,x-9,y-5);R(c,x-18,y-6,18,3,C.bg);R(c,x-17,y-5,16,1,C.plumL);R(c,x,y-4,3,1,C.muted);R(c,x+3,y-13,17,10,C.bg);R(c,x+4,y-9,15,5,'#e0344a');R(c,x+4,y-12,6,4,'#e0344a');R(c,x+5,y-11,3,2,C.glass);R(c,x+14,y-15,4,6,C.bg);R(c,x+15,y-14,2,5,C.amber);for(const q of[-14,-4,7,15])tire(c,x+q,y,t);for(let k=0;k<3;k++){const p=ph(t+k*.4,1.2);R(c,x+14-p*12,y-18-p*9,3,3,`rgba(240,226,238,${.8-p*.8})`)}}],
  ['Conveyor belt',(c,x,y,t)=>{const X=(t*18)%84-14;R(c,0,y-7,56,8,C.bg);R(c,0,y-6,56,2,C.muted);for(let i=0;i<8;i++)R(c,(i*8+t*18)%64-4,y-6,2,2,C.ink);for(let i=0;i<7;i++){disc(c,4+i*8,y-2,1,C.plumL);R(c,4+i*8+(fr(t,2,.3)?1:-1),y-2,1,1,C.ink)}jar(c,X,y-6)},{go:0}],
  ['Propeller',(c,x,y,t)=>{shade(c,x,y,10);const Y=y-11+Math.round(Math.sin(t*4));put(c,S.jar,x,Y);R(c,x,Y-18,1,4,C.muted);const w=[12,7,2,7][fr(t,4,.22)];R(c,x-w,Y-19,w*2+1,1,C.ink);R(c,x-w,Y-20,w,1,C.muted);R(c,x-4,Y,1,2,PAL.a);R(c,x+3,Y,1,2,PAL.a);put(c,S.issue,x,Y+11)}],
  ['Robot vacuum',(c,x,y,t)=>{shade(c,x,y,24);jar(c,x,y-5);R(c,x-12,y-6,24,5,C.bg);R(c,x-11,y-5,22,3,C.edge);R(c,x-11,y-5,22,1,C.muted);R(c,x+7,y-4,2,1,fr(t,2,.8)?C.mint:C.pickleD);R(c,x-9,y-1,4,1,C.bg);R(c,x+5,y-1,4,1,C.bg);for(let k=0;k<2;k++)R(c,x+14+k*3+fr(t,2,.3),y-1-k,1,1,PAL.a)}],
  ['Through a pipe',(c,x,y,t)=>{const X=t%2.4*46-20;R(c,0,y-20,56,21,C.bg);R(c,0,y-19,56,19,'#2a4a6a');for(let k=0;k<4;k++)R(c,X-14-k*5,y-15+k*4,4,1,'#9fe8e0');put(c,S.jar,X,y-2);put(c,S.issue,X+13,y-5);R(c,0,y-18,56,1,'#9fe8e0');R(c,0,y-16,56,1,'#4f7a9a');for(const q of[8,44]){R(c,q,y-22,5,25,C.bg);R(c,q+1,y-21,3,23,C.muted);R(c,q+1,y-21,1,23,C.ink)}},{go:0}]],
 ['almanac-house',"What almanac's building is",'It writes down the state of everything, and prints it. When one line is bad, that becomes an issue.',{H:72,night:1},
  ['Print shop',(c,x,y,t)=>{const X=x-6,p=t%4;wall(c,X-20,y-30,40,30,'#2f7a72','#215a58');gable(c,X,y-46,48,15,C.plumL,C.plum);R(c,X-8,y-42,16,9,C.bg);R(c,X-7,y-41,7,7,'#fff6e0');R(c,X,y-41,7,7,'#fff6e0');R(c,X,y-41,1,7,C.muted);for(let i=0;i<3;i++){R(c,X-6,y-40+i*2,5,1,C.muted);R(c,X+2,y-40+i*2,4,1,C.muted)}
   R(c,X-17,y-26,23,20,C.bg);R(c,X-16,y-25,21,18,'#ffdf98');for(const[q,k]of[[-10,4],[-1,-4]]){disc(c,X+q,y-19,4,C.plumD);spokes(c,X+q,y-19,3,t*k,C.muted)}R(c,X-16,y-14,21,2,'#fff6e0');for(let i=0;i<4;i++)R(c,X-16+(i*5+t*9)%20,y-14,1,1,C.muted);R(c,X-16,y-10,21,3,'#8a5638');door(c,X+13,y,C.lid);
   for(let i=0;i<3;i++)R(c,X+22,y-2-i*2,9,1,'#fff6e0');if(p<2)page(c,X+21,y-22+clamp(p/.9)*5,0);else{page(c,X+21,y-17-clamp((p-2)/.5)*14,1);if(p>2.5)mark(c,X+24,y-45)}}],
  ['A big open book',(c,x,y,t)=>{const p=t%5,n=Math.floor(clamp(p/2.6)*6),bad=p>1.75,X=x-4;wall(c,X-16,y-28,32,28,'#2f7a72','#215a58');windowLit(c,X-13,y-20);windowLit(c,X+7,y-20);door(c,X,y,C.lid);
   for(let i=0;i<22;i++){const h=Math.round(i*.35);for(const q of[X-i-1,X+i]){R(c,q,y-47-h,1,20,C.bg);R(c,q,y-46-h,1,17,i>20?C.muted:'#fff6e0');R(c,q,y-29-h,1,2,C.mag)}}R(c,X-1,y-47,2,20,C.muted);
   for(let i=0;i<6;i++){const full=i<n?1:i===n&&p<2.6?ph(p,2.6/6):0;for(let k=0;k<13*full;k++){const d=(i<3?-17:4)+k;R(c,X+d,y-44+i%3*5-Math.round(Math.abs(d)*.35),1,1,i===3&&bad?PAL.R:C.plum)}}
   if(p<2.6){const d=(n<3?-17:4)+13*ph(p,2.6/6),Y=y-44+n%3*5-Math.abs(d)*.35;for(let k=0;k<9;k++)R(c,X+d+k*.7,Y-k,k>2?3:1,1,k>2?C.glass:C.bg)}
   if(p>3){const u=p-3;page(c,X+8+u*6,y-56-Math.sin(clamp(u/1.4)*3.14)*6,1);if(u<1.2)mark(c,X-2,y-65)}}],
  ['Dials and a paper strip',(c,x,y,t)=>{const p=t%4,bad=p>2&&p<3.7,X=x-6;wall(c,X-20,y-28,40,28,'#2f7a72','#215a58');gable(c,X,y-42,48,13,C.plumL,C.plum);
   R(c,X-11,y-56,1,17,C.ink);const w=[7,4,1,4][fr(t,4,.6)];R(c,X-11-w,y-56,w*2+1,1,C.ink);R(c,X-12-w,y-57,3,3,C.mag);R(c,X-12+w,y-57,3,3,C.mag);R(c,X+9,y-54,1,14,C.ink);R(c,X+5,y-50,9,1,C.amber);R(c,X+12,y-51,2,3,C.amber);
   for(let i=0;i<3;i++){const q=X-14+i*9,hot=bad&&i===1,a=hot?.4:1.6+Math.sin(t*1.3+i*2)*.7;disc(c,q,y-20,4,C.bg);disc(c,q,y-20,3,hot?'#ff9aa4':'#fff6e0');for(let r=0;r<4;r++)R(c,q+Math.cos(a)*r,y-20-Math.sin(a)*r,1,1,hot?PAL.r:C.bg)}
   R(c,X-17,y-12,20,3,C.bg);R(c,X-14,y-10,8,10,'#fff6e0');for(let i=0;i<3;i++)R(c,X-13,y-10+(i*3+t*4)%9,5,1,bad&&i===1?PAL.R:C.muted);for(let i=0;i<8;i++)R(c,X-14-i*1.5,y-1+Math.round(Math.sin(i*1.4+t)),7,2,'#fff6e0');
   door(c,X+13,y,C.lid);if(bad){mark(c,X+24,y-34);page(c,X+21,y-20,1)}}]],
 ['me-phone','Out, on my phone','You liked walking, scrolling and sometimes stopping. This is only about how I hold it.',{night:1,pos:t=>stopgo(t,4.2,2.4).d*14},
  ['Screen faces me',(c,x,y,t)=>{const g=stopgo(t,4.2,2.4),s=g.go?STEP[fr(t,4,.95)]:{},b=s.bob||0;shade(c,x,y,16);shine(c,x,y-15-b);josh(c,x,y,{...s,free:'B'});R(c,x-6,y-10-b,3,3,PAL.H);R(c,x+3,y-10-b,3,3,PAL.H);R(c,x-3,y-12-b,6,8,C.bg);R(c,x-2,y-11-b,4,6,C.plumL);R(c,x-1,y-10-b,1,1,C.ink);R(c,x-2,y-13-b,4,1,'#a7ffe6');R(c,x-5,y-8-b,2,3,PAL.S);R(c,x+3,y-8-b-(g.go?0:fr(t,2,.5)),2,3,PAL.S)}],
  ['Out to the side',(c,x,y,t)=>{const g=stopgo(t,4.2,2.4),s=g.go?STEP[fr(t,4,.95)]:{},b=s.bob||0;shade(c,x,y,16);shine(c,x+11,y-15-b);josh(c,x,y,{...s,free:'R',hx:1});R(c,x+5,y-10-b,4,3,PAL.H);R(c,x+9,y-11-b,3,3,PAL.S);R(c,x+9,y-20-b,7,10,C.bg);R(c,x+10,y-19-b,5,8,'#a7ffe6');for(let i=0;i<3;i++)R(c,x+10,y-19-b+(i*3+Math.floor(t*4))%8,3+i%2,1,'#2f8f98')}]],
 ['farmhand-pack','farmhand packs up','No more boxes. mill is straight above farmhand on the map, so the arrow points up.',{H:62},
  ['Bags by the door',(c,x,y,t)=>{BUILDINGS.farmhand.draw(c,x-8,y,t,{farmhand:1});disc(c,x+14,y-5,5,C.bg);disc(c,x+14,y-5,4,C.mag);R(c,x+11,y-11,7,3,C.bg);R(c,x+12,y-10,5,1,C.amber);R(c,x+20,y-6,8,6,C.bg);R(c,x+21,y-5,6,4,'#4f8fd0');R(c,x+22,y-5,1,4,C.amber);R(c,x+25,y-5,1,4,C.amber)}],
  ['Sign to mill',(c,x,y,t)=>{BUILDINGS.farmhand.draw(c,x-8,y,t,{farmhand:1});R(c,x+18,y-18,2,18,PAL.a);R(c,x+11,y-32,17,17,C.bg);R(c,x+12,y-31,15,15,C.amber);const u=fr(t,2,.8);for(let i=0;i<3;i++)R(c,x+15-i,y-27-u+i,1+i*2,1,C.bg);R(c,x+15,y-25-u,1,6,C.bg);R(c,x+22,y-24,3,7,C.plum);for(let q=0;q<4;q++)for(let r=0;r<4;r++)R(c,x+23+Math.cos(t+q*1.57)*r,y-25+Math.sin(t+q*1.57)*r,1,1,C.plum)}],
  ['The house gets wheels',(c,x,y,t)=>{const p=t%5,b=p>1.5&&ph(t,.4)<.2?1:0,d=Math.round(clamp((p-1.5)/3.5)*7);BUILDINGS.farmhand.draw(c,x-3+d,y-5-b,t,{farmhand:1});R(c,x-22+d,y-6-b,38,3,C.bg);R(c,x-21+d,y-5-b,36,1,'#8a5638');for(const q of[-15,-3,9])wheel(c,x+q+d,y-3,d*.6)}]],
]],
['Changed from your comments. Look right?',[
 ['me-desk','At my desk','I have legs, and the screen is a terminal. I type, think now and then, and walk around the desk.',{room:1},
  ['Types, thinks, walks',(c,x,y,t)=>{const p=t%15;if(p<5||p>13)desk(c,x,y,t,'type');else if(p<7.5)desk(c,x,y,t,'think');else{const A=[[-6,-3],[-19,-3],[-19,3],[17,3],[17,-3],[-6,-3]],L=[13,6,36,6,23];let d=(p-7.5)/5.5*84,i=0;while(i<4&&d>L[i])d-=L[i++];const f=clamp(d/L[i]);desk(c,x,y,t,null,{x:x+A[i][0]+(A[i+1][0]-A[i][0])*f,y:y+A[i][1]+(A[i+1][1]-A[i][1])*f})}}]],
 ['me-leave','Leaving the house','My head stays inside the window. I walk out, then the house fades to dark.',{night:1,H:54},
  ['Walks out, then fades',(c,x,y,t)=>{const p=t%7,w=p-1.5;if(w<0)home(c,x-6,y,true,true);else{dim(c,x-6,y,clamp((p-3.4)/1.3));josh(c,x+15+w*11,y,STEP[fr(t,4,.62)])}}]],
 ['claude-look','Looking into an issue','Reads side to side, then gets it.',{},
  ['Reads, then gets it',(c,x,y,t)=>{const p=t%6,got=p>4.2,e=[0,1,2,2,1,0][fr(t,6,1.4)];shade(c,x-6,y,14);claude(c,x-6,y,got?{hop:p<4.5?3:0}:{eye:e,blink:p>2.7&&p<2.8});put(c,S.issue,x+13,y-2);if(got)mark(c,x-7,y-23);else R(c,x+9,y-9+Math.floor(p/1.4)*2,1+e*3,1,C.mint)}]],
 ['issue-open','An issue goes up','Slaps on, then gets a pin.',{bg:(c,t)=>board(c,t%3.4>.8&&t%3.4<.9?1:0)},
  ['Slaps on, then a pin',(c,x,y,t)=>{const p=t%3.4;if(p<.6)return;const n=p<.7?3:p<.8?2:1;if(p>.8&&p<.95)for(const[a,b]of[[-9,-7],[9,-7],[-9,7],[9,7]])R(c,22+a-1,18+b-1,2,2,PAL.W);n>1?big(c,S.issue,22,18,n):paper(c,22,14);if(p>1.3){const h=Math.round((1-clamp((p-1.3)/.18))*10);R(c,20+h/2,11-h,5,5,C.bg);R(c,21+h/2,12-h,3,3,PAL.R);R(c,21+h/2,12-h,1,1,PAL.W)}}]],
 ['farmhand-build','I build farmhand','One hand fewer.',{H:62},
  ['Dust cloud, then done',(c,x,y,t)=>{const p=t%6,X=x-8,b=p>1&&p<3.6;if(p<2)half(c,X,y);else part(c,X,y,99,t,p>4.2);if(!b)hammer(c,x+20,y,t,0);if(p>.8&&p<4){const g=p<1.2?(p-.8)/.4:p>3.6?(4-p)/.4:1;for(let k=0;k<11;k++){const a=k*.57+Math.floor(t*7)*.9,r=(8+k%3*2)*g,q=X+4+Math.cos(a)*20*g,z=y-15+Math.sin(a*1.3)*13*g;for(let j=-r;j<r;j++){const w=Math.sqrt(r*r-j*j);R(c,q-w,z+j,w*2,1,k%2?'#d9c4d8':'#f0e2ee')}}if(b){const f=fr(t,2,.36);R(c,X+(f?-20:22),y-34,2,7,'#8a5638');R(c,X+(f?-22:20),y-37,6,4,C.ink)}}}]],
]],
['Settled, from your picks',[
 ['me-walk','Walking','',{go:22},['Shuffle',(c,x,y,t)=>{shade(c,x,y,16);put(c,fr(t,2,.29)?S.josh1:S.josh2,x,y)}]],
 ['issue-close','An issue gets closed','',{bg:board},['Check gets stamped on',(c,x,y,t)=>{const p=t%3;paper(c,22,14,p>1.3);if(p>1.05&&p<1.3)big(c,S.check,24,19,p<1.13?3:p<1.21?2:1)},{bg:(c,t)=>board(c,t%3>1.3&&t%3<1.4?1:0)}]],
 ['brent-fail','Brent has trouble','',{H:56},['X marks puff out',(c,x,y,t)=>{BUILDINGS.brent.draw(c,x,y,t);for(let k=0;k<3;k++){const p=ph(t+k*.7,2.1);c.globalAlpha=Math.min(1,2-p*2);put(c,S.fail,x+Math.sin(p*5+k*2)*9,y-26-p*20)}c.globalAlpha=1}]],
 ['farmhand-ask','farmhand needs my ok','',{H:62,night:1},['Claude waits outside',(c,x,y,t)=>{const p=t%5,e=p<1.4?0:p<2.4?1:p<3.4?-1:0;half(c,x-8,y);shade(c,x+18,y,14);claude(c,x+18,y,{eye:e,hop:p<.6?Math.round(Math.abs(Math.sin(p*10))*3):0,blink:p>4.6});if(p<1.6)ask(c,x+17,y-14)}]],
 ['mill-turn','mill turns','',{H:74},['Turns only when it has work',(c,x,y,t)=>{const p=t%6,w=p<3.6,a=Math.floor(t/6)*3.6+Math.min(p,3.6);BUILDINGS.mill.draw(c,x,y,1+a*7);if(!w)R(c,x-4,y-26,9,9,'#2a2450');else for(let k=0;k<3;k++){const q=ph(t+k*.4,1.2);R(c,x+11+q*9,y-4-q*7,2,2,`rgba(255,240,210,${1-q})`)}}]],
]]];
