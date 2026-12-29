// The cast, round 6. Each version is draw(c,x,y,t): stand it at x,y (feet or doorstep) and show it t seconds in.
// Rounds 1 to 3, with the versions that weren't picked, are in this file's git history.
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
// The terminal on my desk: Claude Code in the corner, code scrolling by, a cursor.
function term(c,x,y,t,on){R(c,x,y,19,15,C.bg);R(c,x+1,y+1,17,13,C.plumL);R(c,x+2,y+2,15,11,'#07110f');R(c,x+7,y+15,5,2,C.muted);
 R(c,x+3,y+3,5,2,C.clay);R(c,x+4,y+3,1,1,C.bg);R(c,x+6,y+3,1,1,C.bg);R(c,x+3,y+5,1,1,C.clay);R(c,x+7,y+5,1,1,C.clay);R(c,x+10,y+4,5,1,C.muted);
 const n=on?Math.floor(t*2.5):4;for(let i=0;i<2;i++){const k=n+i;R(c,x+3+(k*7)%4,y+7+i*2,3+(k*5)%6,1,k%5===2?C.mag:C.mint);if(k%3)R(c,x+13,y+7+i*2,2,1,'#0f8a68')}
 R(c,x+3,y+11,1,1,C.amber);const w=on?Math.floor(t*6)%8:0;R(c,x+5,y+11,w,1,C.ink);if(on||t%1>.5)R(c,x+5+w,y+11,1,1,C.mint)}
// me is 'type', 'think', or null when I'm up. up is where I'm walking: behind the desk or in front of it.
const floor=(c,x,y,w,on)=>{R(c,x,y-9,w,9,on?'#7a5a9a':'#2c2648');R(c,x,y-10,w,1,on?'#8a5638':'#221d3a');for(let i=0;i<3;i++)R(c,x,y-7+i*3,w,1,on?'#694b88':'#262040')};
// Coffee, still hot.
const coffee=(c,x,y,t)=>{R(c,x-1,y-6,6,6,C.bg);R(c,x-3,y-5,2,4,C.bg);R(c,x-2,y-4,1,2,'#fff6e0');R(c,x,y-5,4,5,'#fff6e0');R(c,x,y-5,4,1,'#6b3f26');R(c,x,y-3,4,1,C.pink||'#f060b8');for(let i=0;i<3;i++)R(c,x+1+Math.round(Math.sin(t*2.5+i*1.4)),y-8-i*2,1,1,'#a98fb8')};
function desk(c,x,y,t,me,up,boxes){if(up&&up.y<y)josh(c,up.x,up.y,STEP[fr(t,4,.62)]);
 if(me){R(c,x-14,y-19,16,14,C.bg);R(c,x-13,y-18,14,12,C.plumL);josh(c,x-6,y-1,{free:'B',hx:me==='think'?1:0,hy:me==='type'&&fr(t,2,.9)?-1:0});R(c,x-7,y-1,2,1,C.muted);R(c,x-12,y,12,1,C.muted)}
 R(c,x-21,y-9,42,4,C.bg);R(c,x-20,y-9,40,3,'#c98a5a');R(c,x-20,y-6,40,1,'#8a5638');R(c,x-19,y-5,3,5,'#8a5638');R(c,x+16,y-5,3,5,'#8a5638');
 term(c,x+2,y-26,t,me==='type');coffee(c,x-19,y-9,t);R(c,x-15,y-10,17,3,C.bg);for(let i=0;i<7;i++)R(c,x-14+i*2+(i>5?1:0),y-10,1,1,'#cfd6ff');R(c,x-13,y-9,13,1,'#6a6f9e');
 if(me){const k=me==='type'?Math.floor(t*8)%2:0;R(c,x-13,y-12,3,3,PAL.H);R(c,x-11,y-10-k,3,2,PAL.S);R(c,x-1,y-12,3,3,PAL.H);if(me==='think'){R(c,x-2,y-14,3,3,PAL.S);for(let i=0;i<1+fr(t,3,1.8);i++)R(c,x-12+i*5,y-29,2,2,C.edge)}else R(c,x-3,y-11+k,3,2,PAL.S)}
 if(boxes)boxes();if(up&&up.y>=y){shade(c,up.x,up.y,16);josh(c,up.x,up.y,STEP[fr(t,4,.62)])}}
// Loops of walking for a seconds, then standing for b.
const stopgo=(t,a,b)=>({go:t%(a+b)<a,d:Math.floor(t/(a+b))*a+Math.min(t%(a+b),a)}),shine=(c,x,y)=>glow(c,x,y,18,16,[90,230,210],.6);
const layer=c=>{const l=document.createElement('canvas');l.width=c.canvas.width;l.height=c.canvas.height;return[l,l.getContext('2d')]};
function home(c,x,y,on,sit){const[l,q]=layer(c);house(q,x,y,on,4,sit);if(!on){q.globalCompositeOperation='source-atop';q.fillStyle='rgba(22,14,60,.45)';q.fillRect(0,0,l.width,l.height)}c.drawImage(l,0,0)}
function dim(c,x,y,p){home(c,x,y,p<1,false);if(p<=0||p>=1)return;const[l,q]=layer(c);home(q,x,y,false,false);for(let j=0;j<l.height;j++)for(let i=0;i<l.width;i++)if(p<=B4(i,j))q.clearRect(i,j,1,1);c.drawImage(l,0,0)}
// A rope between whoever is driving and Claude.
const rein=(c,x0,y0,x1,y1)=>{for(let i=0;i<=12;i++)R(c,x0+(x1-x0)*i/12,y0+(y1-y0)*i/12+Math.sin(i/12*3.14)*2,1,1,PAL.a)};
const ride=(c,x,y)=>{put(c,FREE.B,x,y);put(c,HEAD,x,y-7);R(c,x-6,y-4,3,3,PAL.H);R(c,x+4,y-4,3,3,PAL.H);R(c,x-3,y-3,2,2,PAL.S);R(c,x+3,y-3,2,2,PAL.S)};
const tire=(c,x,y,t)=>{disc(c,x,y-3,2,C.bg);R(c,x+(fr(t,2,.3)?1:-1),y-3,1,1,C.amber)};
const jar=(c,x,y)=>{put(c,S.jar,x,y);put(c,S.issue,x,y-16)},mark=(c,x,y)=>{R(c,x,y,3,7,C.amber);R(c,x,y+8,3,3,C.amber)};
const PINNED=(()=>{const l=document.createElement('canvas');l.width=10;l.height=10;const q=l.getContext('2d');q.drawImage(S.issue,0,1);R(q,4,0,2,2,PAL.R);R(q,4,0,1,1,PAL.W);return l})();
// farmhand, built up to hh pixels from the ground. Its window stays dark until it is done.
function part(c,x,y,hh,t,lit){const l=document.createElement('canvas');l.width=c.canvas.width;l.height=c.canvas.height;const q=l.getContext('2d');BUILDINGS.farmhand.draw(q,x,y,t,{farmhand:1});if(!lit){R(q,x-12,y-15,6,6,'#2a2450')}if(hh<60)q.clearRect(0,0,l.width,y-hh);c.drawImage(l,0,0);if(lit)glow(c,x-9,y-12,20,18,[255,190,95],.6)}
const frame=(c,x,y)=>BUILDINGS.farmhand.draw(c,x,y,0,{farmhand:0}),half=(c,x,y)=>{frame(c,x,y);part(c,x,y,9,0)};
function hammer(c,x,y,t,on){shade(c,x,y,16);josh(c,x,y,{free:'L'});const up=on&&fr(t,2,.36)===0,hx=x-10,hy=y-10;R(c,x-8,y-11,3,4,PAL.H);R(c,hx,hy,3,3,PAL.S);if(up){R(c,hx,hy-7,2,7,'#8a5638');R(c,hx-2,hy-10,6,4,C.bg);R(c,hx-1,hy-9,4,2,C.ink)}else{R(c,hx-5,hy,6,2,'#8a5638');R(c,hx-8,hy-2,4,6,C.bg);R(c,hx-7,hy-1,2,4,C.ink);if(on){R(c,hx-11,hy-3,1,1,C.amber);R(c,hx-11,hy+4,1,1,C.amber)}}}
const OK=sprite(["....X...XX.","XXX.X.X...X","X.X.XX...X.","X.X.X.X....","XXX.X.X..X."]);
const ask=(c,x,y)=>{R(c,x-8,y-10,17,11,C.bg);R(c,x-7,y-9,15,9,C.ink);R(c,x-1,y+1,3,2,C.bg);R(c,x,y,1,2,C.ink);c.drawImage(OK,x-5,y-7)};
const scurry=(c,x,y,t)=>{shade(c,x,y,14);claude(c,x,y,{legs:fr(t,2,.14)+1,lean:1,eye:1,hop:fr(t,2,.28)?0:0});if(fr(t,3,.42)<2){R(c,x-12-fr(t,3,.42)*2,y-2-fr(t,3,.42),2,2,'rgba(255,220,240,.55)')}};
// Me driving: Claude pulls my desk chair.
const chairRide=(c,x,y,t)=>{shade(c,x-1,y,48);claude(c,x+17,y,{legs:fr(t,2,.25)+1});const b=ph(t,.5)<.16?1:0,Y=y-b;glow(c,x-12,y-18,20,16,[90,230,210],.4);R(c,x-20,Y-25,16,16,C.bg);R(c,x-19,Y-24,14,14,C.plumL);ride(c,x-12,Y-9);R(c,x-21,Y-10,18,4,C.bg);R(c,x-20,Y-9,16,2,C.plumL);
   R(c,x-17,Y-9,10,1,PAL.J);R(c,x-17,Y-8,4,3,PAL.J);R(c,x-11,Y-8,4,3,PAL.J);R(c,x-17,Y-5,4,1,PAL.N);R(c,x-11,Y-5,4,1,PAL.N);R(c,x-13,y-5,2,2,C.muted);R(c,x-18,y-3,13,1,C.muted);for(const q of[-18,-12,-6])R(c,x+q,y-2,2,2,C.bg);
   R(c,x-16,Y-14,9,5,C.bg);R(c,x-15,Y-13,7,3,C.muted);R(c,x-12,Y-12,1,1,C.mint);R(c,x-3,y-7,12,1,PAL.a)};
// A timer driving: Claude pulls the jar.
const pad=(c,x,y)=>{R(c,x-10,y-2,20,4,C.bg);for(let i=0;i<6;i++)R(c,x-9+i*3,y-1,3,2,i%2?C.plumL:C.amber)};
const jarRide=(c,x,y,t,still)=>{const b=!still&&ph(t,.4)<.14?1:0,X=x-11,Y=y-6-b;shade(c,x-1,y,46);put(c,S.jar,X,Y);R(c,X-9,Y-1,18,3,C.bg);R(c,X-8,Y-1,16,1,C.plumL);tire(c,X-5,y,still?0:t);tire(c,X+5,y,still?0:t);disc(c,X,Y-19,4,C.bg);disc(c,X,Y-19,3,'#fff6e0');const a=1.57-Math.floor(t*4)*.52;for(let r=0;r<3;r++)R(c,X+Math.cos(a)*r,Y-19-Math.sin(a)*r,1,1,PAL.R);rein(c,X+6,Y-8,x+7,y-7);
   const l=X+27;if(still){shade(c,l,y,14);claude(c,l,y,{blink:t%3.7>3.5})}else scurry(c,l,y,t)};
// Me driving from my phone: Claude brings the phone along, with me on a call.
const FACE=sprite(["..KKKK..",".KKKKKK.",".KSSSSK.",".GGSGGG.",".SWSWSS.",".SBBBBS.",".BBmmBB.","..BBBB.."]);
const pixel=(c,x,y,r,col)=>{for(let j=-r;j<=r;j++){const w=Math.floor(Math.sqrt(r*r+r*.6-j*j));R(c,x-w,y+j,w*2+1,1,col)}};
// Small and upright: call screen on top, hang-up and mute at the bottom, and it rings a little.
function phoneCall(c,x,y,t,video){const n=fr(t,3,1.2);R(c,x-6,y-19,13,19,C.bg);R(c,x-7,y-18,15,17,C.bg);R(c,x-6,y-18,13,17,video?'#3f8f9c':'#2b2f5e');R(c,x-1,y-18,3,1,C.bg);
 if(video){R(c,x-6,y-7,13,1,'#2b2f5e');put(c,FACE,x,y-7);R(c,x+3,y-17,3,3,PAL.O)}else{pixel(c,x,y-12,4,'#8fe3d4');put(c,FACE,x,y-8);for(let i=0;i<3;i++)R(c,x-2+i*2,y-6,1,1,i<=n?C.ink:'#5a5f96')}
 R(c,x-4,y-4,3,3,'#ff4f64');R(c,x+2,y-4,3,3,video?'#cfd6ff':C.mint)}
const waves=(c,x,y,t)=>{const n=fr(t,4,1.2);for(let i=0;i<n;i++){const h=3+i*3;R(c,x-i*3,y-h/2,1,h,'#a7ffe6');R(c,x-i*3+1,y-h/2-1,1,1,'#a7ffe6');R(c,x-i*3+1,y+h/2,1,1,'#a7ffe6')}};
const callCart=video=>(c,x,y,t,still)=>{const b=!still&&ph(t,.4)<.14?1:0,X=x-10,Y=y-6-b;shade(c,x+1,y,38);glow(c,X,Y-9,14,15,[90,230,210],.4);phoneCall(c,X,Y,t,video);waves(c,X-10,Y-12,t);
 R(c,X-8,Y-1,17,3,C.bg);R(c,X-7,Y-1,15,1,C.plumL);tire(c,X-4,y,still?0:t);tire(c,X+5,y,still?0:t);rein(c,X+8,Y-3,x+6,y-7);if(still){shade(c,x+15,y,14);claude(c,x+15,y,{blink:t%3.7>3.5})}else scurry(c,x+15,y,t)};
const phoneRide=callCart(0);
// No cart: Claude carries the call on its back.
const callBack=(c,x,y,t)=>{const b=ph(t,.4)<.14?1:0;glow(c,x,y-20,14,15,[90,230,210],.4);scurry(c,x,y,t);phoneCall(c,x,y-9-b,t,0);waves(c,x-10,y-21-b,t)};
// Me somewhere off the farm, in a bubble that points off the right edge.
const elsewhere=(c,x,y,t)=>{const k=fr(t,3,9.6),L=x-25,T=y-19;for(let i=0;i<9;i++)R(c,x+24+i,y-6+i*.5,1,11-i,C.ink);R(c,L-1,T-2,52,42,C.ink);R(c,L-2,T-1,54,40,C.ink);c.save();c.beginPath();c.rect(L,T,50,38);c.clip();
   if(k==0){R(c,L,T,50,38,'#4a3a78');R(c,L,T+31,50,7,'#352a5c');R(c,L+1,T+15,28,16,C.bg);R(c,L+2,T+16,26,9,'#38b68c');josh(c,x-10,y+12);R(c,L+2,T+24,26,7,'#2a8a6c');R(c,L+2,T+24,26,1,'#5fd3a8');const f=['#a7ffe6','#ff9ad6','#ffe08a'][fr(t,3,1.5)];R(c,L+36,T+13,3,15,C.bg);R(c,L+37,T+14,1,13,f);R(c,L+34,T+28,11,3,C.bg);glow(c,L+33,T+20,16,16,[167,255,230],.35)}
   else if(k==1){R(c,L,T,50,38,'#ffdf98');R(c,L+30,T+4,13,12,C.bg);R(c,L+31,T+5,11,10,'#f060b8');R(c,L+31,T+10,11,5,'#6a3a86');josh(c,x-8,y+16,{free:'R'});const up=t%3.2>2;R(c,x-3,y+4,4,3,PAL.H);R(c,x+(up?-3:1),y+(up?-1:2),5,5,C.bg);R(c,x+(up?-2:2),y+(up?0:3),3,3,'#fff6e0');for(let i=0;i<3;i++)R(c,x+(up?-1:3)+Math.round(Math.sin(t*3+i)),y-(up?4:1)-i*2,1,1,'#c98a5a');R(c,L,T+31,50,7,'#c98a5a');R(c,L,T+31,50,1,'#8a5638')}
   else{gradient(c,L,T,50,22,['#8a3c9e','#f060b8','#ffb870']);R(c,L,T+20,50,18,'#2f7f6a');R(c,L,T+31,50,5,'#cf93b4');for(let i=0;i<3;i++){const q=((i*27-t*10)%81+81)%81;tree(c,L-12+q,T+29,i%2+1)}josh(c,x,y+15,STEP[fr(t,4,.62)])}
   c.restore()};
// Plain code with an issue.
const flyJar=(c,x,y,t,empty,lift=1)=>{shade(c,x,y,8);const Y=y-Math.round(17*lift)+(lift<1?0:Math.round(Math.sin(t*4)));put(c,S.jar,x,Y);R(c,x,Y-18,1,4,C.muted);const w=lift>0?[12,7,2,7][fr(t,4,.22)]:9;R(c,x-w,Y-19,w*2+1,1,C.ink);R(c,x-w,Y-20,w,1,C.muted);R(c,x-4,Y,1,2,PAL.a);R(c,x+3,Y,1,2,PAL.a);if(!empty)put(c,S.issue,x,Y+11)};
// almanac's building, with its door 1 right of x.
const almanacHouse=(c,x,y,t,p=t%9)=>{const X=x-14,out=p<2.6?1:p<3.4?1-(p-2.6)/.8:p<5.6?0:clamp((p-5.6)/.8),busy=out===0,bad=p>4.4||p<1,B=X+35-Math.round((1-out)*(2-(1-out))*29);
   for(let i=0;i<13;i++){const h=Math.round(i*.3);for(const s of[-1,1]){const q=s<0?B-i-1:B+i;R(c,q,y-25-h,1,17,C.bg);R(c,q,y-24-h,1,14,i>11?C.muted:'#fff6e0');R(c,q,y-10-h,1,2,C.mag)}}R(c,B-1,y-25,2,17,C.muted);for(let i=0;i<6;i++)for(let k=0;k<8;k++){const d=(i<3?-10:3)+k;if(i%3!==2||k<5)R(c,B+d,y-22+i%3*4-Math.round(Math.abs(d)*.3),1,1,i===3&&bad?PAL.R:C.plum)}
   if(out>.05)R(c,X+18,y-9,B-X-14,3,C.muted);
   wall(c,X-20,y-28,40,28,'#2f7a72','#215a58');R(c,X-11,y-56,1,22,C.ink);R(c,X+9,y-54,1,20,C.ink);gable(c,X,y-42,48,13,C.plumL,C.plum);
   const w=[7,4,1,4][fr(t,4,.6)];R(c,X-11-w,y-56,w*2+1,1,C.ink);R(c,X-12-w,y-57,3,3,C.mag);R(c,X-12+w,y-57,3,3,C.mag);R(c,X+5,y-50,9,1,C.amber);R(c,X+12,y-51,2,3,C.amber);
   {const a=1.6+Math.sin(t*(busy?5:1.3))*.9;disc(c,X-14,y-20,4,C.bg);disc(c,X-14,y-20,3,'#fff6e0');for(let r=0;r<4;r++)R(c,X-14+Math.cos(a)*r,y-20-Math.sin(a)*r,1,1,C.bg);
    R(c,X-8,y-25,13,10,C.bg);R(c,X-7,y-24,11,8,bad?'#4a1426':'#07110f');for(let i=0;i<11;i++){const k=i+Math.floor(t*(busy?14:5)),v=bad?[0,-3,3,-2,1][k%5]:[0,0,-1,0,1,0,0][k%7];R(c,X-7+i,y-20+v,1,1,bad?PAL.R:C.mint)}
    const v=3+Math.round(Math.sin(t*(busy?3:.8))*1.5)+(bad?2:0);R(c,X+8,y-26,6,11,C.bg);R(c,X+9,y-25,4,9,'#fff6e0');R(c,X+9,y-16-v,4,v,bad?PAL.R:C.amber);for(let i=0;i<3;i++)R(c,X+9,y-24+i*3,1,1,C.muted)}
   R(c,X-17,y-12,20,3,C.bg);R(c,X-14,y-10,8,10,'#fff6e0');for(let i=0;i<3;i++)R(c,X-13,y-10+(i*3+(busy?Math.floor(t*10):0))%9,5,1,bad&&i===1?PAL.R:C.muted);for(let i=0;i<4;i++)R(c,X-14-i*1.5,y-1+Math.round(Math.sin(i*1.4+(busy?t*3:0))),7,2,'#fff6e0');
   door(c,X+13,y,C.lid);if(p>6.4)mark(c,B+4,y-43)};
// Out on my phone.
const phoneWalk=(c,x,y,t)=>{const g=stopgo(t,4.2,2.8),s=g.go?STEP[fr(t,4,.95)]:{},b=s.bob||0;shade(c,x,y,16);if(g.go){shine(c,x,y-15-b);josh(c,x,y,{...s,free:'B'});R(c,x-6,y-10-b,3,3,PAL.H);R(c,x+3,y-10-b,3,3,PAL.H);R(c,x-3,y-12-b,6,8,C.bg);R(c,x-2,y-11-b,4,6,C.plumL);R(c,x-1,y-10-b,1,1,C.ink);R(c,x-2,y-13-b,4,1,'#a7ffe6');R(c,x-5,y-8-b,2,3,PAL.S);R(c,x+3,y-8-b,2,3,PAL.S)}
   else{shine(c,x+11,y-15);josh(c,x,y,{free:'R',hx:1});R(c,x+5,y-10,4,3,PAL.H);R(c,x+9,y-11,3,3,PAL.S);R(c,x+9,y-20,7,10,C.bg);R(c,x+10,y-19,5,8,'#a7ffe6');for(let i=0;i<3;i++)R(c,x+10,y-19+(i*3+Math.floor(t*4))%8,3+i%2,1,'#2f8f98')}};
// farmhand with its sign up.
const parked=(c,P,t)=>{const[x,y]=P.pad;flyJar(c,x,y,t,1,0)};
const packing=(c,x,y,t)=>{BUILDINGS.farmhand.draw(c,x-8,y,t,{farmhand:1});R(c,x+18,y-18,2,18,PAL.a);R(c,x+11,y-32,17,17,C.bg);R(c,x+12,y-31,15,15,C.amber);const u=fr(t,2,.8);for(let i=0;i<3;i++)R(c,x+15-i,y-27-u+i,1+i*2,1,C.bg);R(c,x+15,y-25-u,1,6,C.bg);R(c,x+22,y-24,3,7,C.plum);for(let q=0;q<4;q++)for(let r=0;r<4;r++)R(c,x+23+Math.cos(t+q*1.57)*r,y-25+Math.sin(t+q*1.57)*r,1,1,C.plum)};
// Me at the desk: types, thinks, walks around it.
const atDesk=(c,x,y,t,boxes)=>{const p=t%17;if(p<5||p>15)desk(c,x,y,t,'type',null,boxes);else if(p<7.5)desk(c,x,y,t,'think',null,boxes);else{const A=[[-6,-5],[28,-5],[28,0],[6,0],[28,0],[28,-5],[-6,-5]],L=[34,5,22,22,5,34];let d=(p-7.5)/7.5*122,i=0;while(i<5&&d>L[i])d-=L[i++];const f=clamp(d/L[i]);desk(c,x,y,t,null,{x:x+A[i][0]+(A[i+1][0]-A[i][0])*f,y:y+A[i][1]+(A[i+1][1]-A[i][1])*f},boxes)}};
// Me building farmhand, which stands 8 left of x. Takes 7 seconds.
const buildFarm=(c,x,y,t)=>{const p=t%8.5,X=x-8,busy=p>.4&&p<2.6,g=clamp((p-2)/.6)*(1-clamp((p-5)/.6));if(p<3.6)half(c,X,y);else part(c,X,y,99,t,p>6.2);
   if(p<2.7)hammer(c,x+20,y,t,busy);else if(p>4.9){shade(c,x+20,y,16);put(c,S.josh0,x+20,y);R(c,x+8,y-1,7,2,'#8a5638');R(c,x+5,y-4,4,6,C.bg);R(c,x+6,y-3,2,4,C.ink)}
   if(p>=2.7&&p<=4.9){const f=fr(t,2,.36),a=x+(f?14:4),z=y-(f?36:31);R(c,a,z+6,4,20,PAL.H);R(c,a,z+3,4,3,PAL.S);R(c,a+1,z-4,2,7,'#8a5638');R(c,a-3,z-8,9,5,C.bg);R(c,a-2,z-7,7,3,C.ink)}
   if(g>0)for(let k=0;k<14;k++){const a=k*.45+Math.floor(t*7)*.9,r=(8+k%3*2)*g,q=X+9+Math.cos(a)*22*g,z=y-10+Math.sin(a*1.3)*9*g;for(let j=-r;j<r;j++){const w=Math.sqrt(r*r-j*j);R(c,q-w,z+j,w*2,1,k%2?'#d9c4d8':'#f0e2ee')}}};
const CAST=[
['Which one?',[
 ['phone-pull','Claude carts my phone around','Smaller, and now it is a phone call. The story uses the first one for now.',{go:20},['A call, ringing',phoneRide],['A video call',callCart(1)],['On its back, no cart',callBack]],
]],
['Settled',[
 ['elsewhere','Me, somewhere else','While I am away from the farm. The bubble points off the edge of the screen.',{H:62,W:76},['Couch, coffee, a walk',(c,x,y,t)=>elsewhere(c,x-4,y-22,t)]],
 ['farmhand-build','I build farmhand','A few swings first, then dust. My arm is on the hammer, and I put it down when I finish.',{H:62},['Hammers, dust, done',buildFarm]],
 ['claude-pull','Claude carts me around','When I am driving. Now with legs.',{go:22},
  ['My desk chair',chairRide]],
 ['claude-alone','Claude on its own','A timer is driving, so the jar rides and Claude pulls. Same idea as me in the chair.',{go:20},
  ['Scurries, pulling the jar',jarRide]],
 ['code-who','What plain code looks like','almanac sends it with an issue. It flies higher now.',{go:20},
  ['Propeller',flyJar]],
 ['almanac-house',"almanac's building",'The dials watch, the strip prints. The book slides out with the latest, and goes back in to be updated.',{H:72,W:76,night:1},
  ['Dials, a paper strip, and the book',almanacHouse]],
 ['me-phone','Out, on my phone','Both ways. I walk with it in front of me, then stop and hold it out.',{night:1,pos:t=>stopgo(t,4.2,2.8).d*14},
  ['Walks, stops, looks',phoneWalk]],
 ['me-desk','At my desk','A lower desk, so I fit it. I walk round the open side now.',{room:1,W:76},['Types, thinks, walks',atDesk]],
 ['me-leave','Leaving the house','It starts going dark as soon as I am out the door.',{night:1,H:54},
  ['Walks out, then fades',(c,x,y,t)=>{const p=t%6,w=p-1.5;if(w<0)home(c,x-6,y,true,true);else{dim(c,x-6,y,clamp((w-.2)/1.1));josh(c,x+15+w*11,y,STEP[fr(t,4,.62)])}}]],
 ['issue-open','An issue goes up','A smaller pin, already in it when it lands.',{bg:(c,t)=>board(c,t%3>.8&&t%3<.9?1:0)},
  ['Slaps on, pin and all',(c,x,y,t)=>{const p=t%3;if(p<.6)return;const n=p<.7?3:p<.8?2:1;if(p>.8&&p<.95)for(const[a,b]of[[-9,-7],[9,-7],[-9,7],[9,7]])R(c,22+a-1,18+b-1,2,2,PAL.W);n>1?big(c,PINNED,22,18,n):c.drawImage(PINNED,17,13)}]],
 ['mill-turn','mill turns','When it has work. Then a pull request goes up at the forge, for me to merge.',{H:74,W:80},
  ['Turns, then a pull request',(c,x,y,t)=>{const p=t%7,w=p<3.6,a=Math.floor(t/7)*3.6+Math.min(p,3.6),X=x-14,q=clamp((p-3.7)/1.1);R(c,x+25,y-12,2,12,PAL.a);R(c,x+16,y-30,21,19,C.bg);R(c,x+17,y-29,19,17,PAL.a);R(c,x+17,y-29,19,1,'#d3a144');BUILDINGS.mill.draw(c,X,y,1+a*7);
   if(!w)R(c,X-4,y-26,9,9,'#2a2450');else for(let k=0;k<3;k++){const z=ph(t+k*.4,1.2);R(c,X+11+z*9,y-4-z*7,2,2,`rgba(255,240,210,${1-z})`)}
   if(q>0){const e=1-(1-q)*(1-q);put(c,S.pr,X+(x+27-X)*e,y-2-14*e-Math.sin(q*3.14)*12);if(q>=1&&p<5)for(const[f,g]of[[-9,-26],[8,-26],[-9,-13],[8,-13]])R(c,x+27+f,y+g,2,2,PAL.W)}}]],
 ['farmhand-pack','farmhand packs up','',{H:62},['Sign to mill',packing]],
 ['claude-look','Looking into an issue','',{},['Reads, then gets it',(c,x,y,t)=>{const p=t%6,got=p>4.2,e=[0,1,2,2,1,0][fr(t,6,1.4)];shade(c,x-6,y,14);claude(c,x-6,y,got?{hop:p<4.5?3:0}:{eye:e,blink:p>2.7&&p<2.8});put(c,S.issue,x+13,y-2);if(got)mark(c,x-7,y-23);else R(c,x+9,y-9+Math.floor(p/1.4)*2,1+e*3,1,C.mint)}]],
 ['me-walk','Walking','',{go:22},['Shuffle',(c,x,y,t)=>{shade(c,x,y,16);put(c,fr(t,2,.29)?S.josh1:S.josh2,x,y)}]],
 ['issue-close','An issue gets closed','',{bg:board},['Check gets stamped on',(c,x,y,t)=>{const p=t%3;paper(c,22,14,p>1.3);if(p>1.05&&p<1.3)big(c,S.check,24,19,p<1.13?3:p<1.21?2:1)},{bg:(c,t)=>board(c,t%3>1.3&&t%3<1.4?1:0)}]],
 ['brent-fail','Brent has trouble','',{H:56},['X marks puff out',(c,x,y,t)=>{BUILDINGS.brent.draw(c,x,y,t);for(let k=0;k<3;k++){const p=ph(t+k*.7,2.1);c.globalAlpha=Math.min(1,2-p*2);put(c,S.fail,x+Math.sin(p*5+k*2)*9,y-26-p*20)}c.globalAlpha=1}]],
 ['farmhand-ask','farmhand needs my ok','',{H:62,night:1},['Claude waits outside',(c,x,y,t)=>{const p=t%5,e=p<1.4?0:p<2.4?1:p<3.4?-1:0;half(c,x-8,y);shade(c,x+18,y,14);claude(c,x+18,y,{eye:e,hop:p<.6?Math.round(Math.abs(Math.sin(p*10))*3):0,blink:p>4.6});if(p<1.6)ask(c,x+17,y-14)}]],
]]];
