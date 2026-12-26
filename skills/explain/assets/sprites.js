// The small drawings: builder, character, trees, the ground of a house. One letter is one pixel in the colour of P.
const P={k:'#2b2540',s:'#f8cda6',d:'#e0a27c',r:'#dc4b3e',b:'#3d74cf',B:'#2c559c',n:'#8a5632',N:'#5f3a22',m:'#59647a',M:'#8b98b0',y:'#ffd24a',o:'#f58b2c',p:'#3b4768',c:'#fff1d6',C:'#e9cfa2',g:'#5fb765',G:'#3f8f4c',e:'#ffe58a',v:'#8757c9',t:'#1f9c98',q:'#dd5794'};
const BUILDER=`....kkkkkkk.....
...kyyyyyyyk....
..kyeeyyyyyyk...
..kyeyyyyyyyk...
.kkkkkkkkkkkkk..
...ksssssssk....
...ksssssssk....
...ksskssksk....
...ksskssksk....
...ksssssssk....
....kssddsk.....
...kkkkkkkkk....
..kboeoooeobk...
.kbboeoooeobbk..
.kbboeoooeobbk..
.kbbeeeeeeebk...
.kssoeoooeokk...
..kkoeoooeok....
...kpppppppk....
...kpppkpppk....
...kppk.kppk....
..knnnk.knnnk...`,
HERO=`...kkkkkk...
..kbbbbbbk..
.kbbbbbbbbk.
.kBBBBBBBBBk
..kssssssk..
..kskssksk..
..kssssssk..
...kssssk...
..krrrrrrk..
.kyyyyyyyyk.
.ksyyyyyysk.
..kyyyyyyk..
..kppppppk..`,
LEGS=[`..kppkkppk..
..kkk..kkk..`,`..kppkkkk...
..kkk.......`,`...kkkkppk..
.......kkk..`],
TREE=`...kkkk...
..kggggk..
.kgggggGk.
kgggeggGGk
kggggggGGk
kgggggGGGk
.kggGGGGk.
..kkkkkk..
....kn....
....kn....`,
PINE=`.....k.....
....kgk....
....kgk....
...kggGk...
...kggGk...
..kggggGk..
...kggGk...
..kggggGk..
.kgggggGGk.
..kggggGk..
.kgggggGGk.
kgggggggGGk
.kkkkkkkkk.
....knk....
....knk....`;
function put(c,s,x,y,flip){s.split('\n').forEach((r,j)=>{for(let i=0;i<r.length;i++){const q=P[r[i]];if(q){c.fillStyle=q;c.fillRect(x+(flip?r.length-1-i:i),y+j,1,1)}}})}
const dot=(c,q,x,y,w=1,h=1)=>{c.fillStyle=q;c.fillRect(Math.round(x),Math.round(y),w,h)};
const rnd=(a,b=0)=>{let h=(a*374761393+b*668265263)|0;h=Math.imul(h^(h>>>13),1274126177);return((h^(h>>>16))>>>0)/4294967296};
function line(c,q,x0,y0,x1,y1,w=1){const n=Math.max(Math.abs(x1-x0),Math.abs(y1-y0))|0||1;for(let i=0;i<=n;i++)dot(c,q,x0+(x1-x0)*i/n,y0+(y1-y0)*i/n,w,w)}
// the builder at work: the hammer goes up slowly and comes down fast, then dust and a few sparks
function builder(c,x,base,t){
 const u=t/760%1,hit=u>.62&&u<.86,a=u<.5?-.25-u*1.7:u<.62?-1.1+(u-.5)*7.1:-.25,cx=x-19,cy=base-22,bx=x+3,by=base-6;
 for(const q of[0,13]){dot(c,P.k,bx+q-1,by+2,4,5);dot(c,P.n,bx+q,by+3,2,3)}  // a beam on two legs
 dot(c,P.k,bx-3,by-2,22,5);dot(c,'#dba76c',bx-2,by-1,20,3);dot(c,'#a8703f',bx-2,by+1,20,1);
 for(const[i,j]of[[0,0],[5,0],[2,-3]]){dot(c,P.k,bx+17+i,base-4+j,6,4);dot(c,'#c9614a',bx+18+i,base-3+j,4,2)}
 put(c,BUILDER,cx,cy);if(t/2600%1<.05){dot(c,P.s,cx+6,cy+7,1,2);dot(c,P.s,cx+9,cy+7,1,2)}
 const sx=cx+11,sy=cy+14,hx=sx+Math.cos(a)*6,hy=sy+Math.sin(a)*6,ex=hx+Math.cos(a)*7,ey=hy+Math.sin(a)*7,nx=-Math.sin(a),ny=Math.cos(a);
 line(c,P.k,sx-1,sy-1,hx-1,hy-1,4);line(c,P.b,sx,sy,hx,hy,2);line(c,P.N,hx,hy,ex,ey,2);
 line(c,P.k,ex-nx*4-1,ey-ny*4-1,ex+nx*4-1,ey+ny*4-1,5);line(c,P.M,ex-nx*3,ey-ny*3,ex+nx*3,ey+ny*3,3);dot(c,P.s,hx-1,hy-1,3,3);
 if(hit){const v=(u-.62)/.24;c.globalAlpha=1-v;for(let i=0;i<5;i++)dot(c,i%2?'#ffd24a':'#fff',ex+(i-2)*(2+v*3),by-3-Math.sin(v*3.14)*(3+i%3*2),1+(i%2),1+(i%2));c.globalAlpha=1}}
// an agent that works for Claude: a small human with a magnifying glass, or with a hammer if it changes something; (x, y) is where the feet are
const WORKER=`..kkkkk..
.khhhhhk.
kkkkkkkkk
.ksksksk.
.ksssssk.
.kkhhhkk.
kshhhhhsk
.khhhhhk.`,FEET=[`..kpkpk..
..kk.kk..`,`..kpkkk..
..kk.....`,`..kkkpk..
.....kk..`],COATS=['r','g','v','t','q','M'],DRESSED=COATS.map(q=>WORKER.replace(/h/g,q)),ASK=['111','001','011','000','010'];
function agent(c,x,y,t,coat,builds,pose){
 const step=pose.step?[0,1,0,2][(t/120|0)%4]:0,up=step?1:0,d=pose.flip?-1:1,still=!pose.step,Y=y-10-up;
 c.globalAlpha*=.25;dot(c,'#1b2a3a',x-3,y-1,7,2);c.globalAlpha*=4;
 put(c,FEET[step],x-4,y-2-up);put(c,DRESSED[coat],x-4,Y);
 if(builds){const hit=still&&t/260%2<1,a=hit?.2:-1.1,hx=x+5*d,hy=Y+7,ex=hx+Math.cos(a)*6*d,ey=hy+Math.sin(a)*6;line(c,P.k,hx-1,hy-1,ex-1,ey-1,3);line(c,P.n,hx,hy,ex,ey);dot(c,P.k,ex-2,ey-2,5,4);dot(c,P.M,ex-1,ey-1,3,2);if(hit){dot(c,'#ffd24a',ex+3*d,ey-2);dot(c,'#fff',ex+4*d,ey+1)}return}
 const gx=x+7*d,gy=still?Y+4:Y+7;line(c,P.N,gx-d,gy+3,gx-2*d,gy+4);dot(c,P.k,gx-1,gy-2,3,5);dot(c,P.k,gx-2,gy-1,5,3);dot(c,'#d3f1ff',gx-1,gy-1,3,3);dot(c,'#fff',gx-1+(t/300|0)%3,gy-1);
 if(pose.asks){dot(c,P.k,x-3,Y-10,7,9);dot(c,P.k,x-4,Y-9,9,7);dot(c,'#fff',x-3,Y-9,7,7);dot(c,'#fff',x-2,Y-10,5,9);dot(c,P.k,x-1,Y-1,2,1);ASK.forEach((r,j)=>[...r].forEach((q,i)=>q=='1'&&dot(c,'#1f55c4',x-1+i,Y-8+j)))}}
// one round around a house, 64 wide, from the middle of its back edge: [x, y, stops here to look]
const LOOP=[[-22,39,1],[-6,40],[12,40,1],[27,37],[30,22,1],[20,8],[-20,8],[-30,22,1]];
const LAP=LOOP.flatMap(([x,y,stop],k)=>{const[a,b]=LOOP[(k+1)%LOOP.length];return[...(stop?[{x,y,a:x,b:y,d:2.4,stop,k}]:[]),{x,y,a,b,d:Math.hypot(a-x,b-y)/15,k}]}),ROUND=LAP.reduce((n,l)=>n+l.d,0);
const since=k=>LAP.slice(0,LAP.findIndex(l=>l.k==k)).reduce((n,l)=>n+l.d,0);  // when the round is at this corner
function around(t){t%=ROUND;for(const l of LAP){if(t<l.d){const e=t/l.d;return{x:l.x+(l.a-l.x)*e,y:l.y+(l.b-l.y)*e,step:!l.stop,flip:l.stop?l.x>0:l.a<l.x,asks:l.stop&&l.k!=2&&t>.5}}t-=l.d}return around(0)}
// Claude at rest: asleep under a blanket that goes up and down, while a few letters z rise; (x, y) is where the feet would be
const SLEEP=`...kkkkk..............
..kbbbbbk.............
.kbbbbbbBk.kkkkkkk....
kkbbbbssskkcccccccck..
kckBBssssskttttttttykk
kccksskkskttttttttttyk
kccksssssktttttttttttk
kccckssskkttttttttttk.
.kkkkkkkkkkkkkkkkkkk..`,ZED=['1111,0010,0100,1111','11111,00010,00100,01000,11111','111111,000011,000110,001100,011000,111111'].map(z=>z.split(','));
function zed(c,n,x,y){const all=(q,f)=>ZED[n].forEach((r,j)=>[...r].forEach((on,i)=>on=='1'&&f(q,x+i,y+j)));all(P.B,(q,i,j)=>{dot(c,q,i+1,j+1)});all('#fff',(q,i,j)=>dot(c,q,i,j))}
function asleep(c,x,y,t){
 const X=x-11,Y=y-9,a=c.globalAlpha;
 c.globalAlpha=a*.25;dot(c,'#1b2a3a',X+1,y-1,21,2);c.globalAlpha=a;put(c,SLEEP,X,Y);
 if(t/1500%1<.5){dot(c,P.k,X+12,Y+1,6,1);dot(c,P.c,X+12,Y+2,6,1)}
 for(let i=0;i<3;i++){const u=(t/4200+i/3)%1;c.globalAlpha=a*Math.min(1,u*8,(1-u)*4);zed(c,u*3|0,X+7+u*20+Math.sin(u*9)*1.5,Y-7-u*20)}c.globalAlpha=a}
// a red flag that says NEW, for what changed since the reader last looked
const NEW=['1001 111 10101','1101 100 10101','1011 110 10101','1001 100 10101','1001 111 01010'];
function pennant(c,x,y,t){dot(c,P.k,x-1,y-1,3,24);dot(c,'#c9a26d',x,y,1,22);dot(c,P.k,x+1,y-1,20,11);dot(c,'#e02f3a',x+2,y,18,9);if(t/500%2<1)dot(c,'#f4646c',x+2,y,18,1);
 NEW.forEach((r,j)=>[...r].forEach((q,i)=>q=='1'&&dot(c,'#fff',x+4+i,y+2+j)))}
const GR={built:['#b6ecae','#9add93','#cdf5c5','#6dbb6c'],cooking:['#ffd793','#f7c272','#ffe6b7','#dd9a44'],planned:['#d2d7dd','#c0c7cf','#e1e5e9','#98a2ad'],square:['#dcc8a0','#cdb688','#ebdcba','#a98d5e']};
// The piece of ground a house stands on: a lawn with a white fence, a building site with barriers, or stakes and a rope; the village square is paved.
// (x, y) is the middle of its back edge. `ring` colors a band around it.
const DEEP=42;
function plot(c,x,y,w,st,seed,ring,thin){
 const g=GR[st],r=7,half=w/2-1+(st=='square')*5,out=(i,j)=>Math.hypot(Math.max(Math.abs(i-x)-half+r,0),Math.max(y+r-j,0,j-y-DEEP+r))-r;
 for(let j=y-8;j<y+DEEP+8;j++)for(let i=Math.floor(x-half)-8;i<x+half+8;i++){const d=out(i,j),n=rnd(i+seed*99,j);
  if(d<=0)dot(c,d>-1?g[3]:n<.05?g[1]:n>.96?g[2]:g[0],i,j);else if(ring&&d<(thin?3:7))dot(c,d<=1?'#ffffff':d<6?ring:P.k,i,j)}
 const l=Math.round(x-half)+3,e=Math.round(x+half)-4,b=y+DEEP-6;
 if(st=='built'){
  for(let i=l+3;i<e-3;i++)dot(c,'#e8efe0',i,y+3);
  for(let i=l+3;i<e-3;i+=4){dot(c,'#ffffff',i,y,2,6);dot(c,'#a9c79c',i+2,y+1,1,5)}
  for(let j=y+6;j<b;j+=5)for(const i of[l,e-1]){dot(c,'#a9c79c',i,j+4,2,1);dot(c,'#ffffff',i,j,2,4)}
 }else if(st=='cooking'){
  for(let i=l+3;i<e-3;i++)dot(c,(i>>2)%2?'#ffffff':'#e8622c',i,y+1,1,3);
  for(let i=l+4;i<e-3;i+=13)dot(c,P.N,i,y+4,1,3);
  for(let j=y+7;j<b;j++)for(const i of[l,e-1])dot(c,(j>>2)%2?'#ffffff':'#e8622c',i,j,2,1);
 }else if(st=='planned'){
  for(let i=l+2;i<e-2;i++)if(i%4<2)dot(c,'#7d8896',i,y+3);for(let j=y+4;j<b;j++)if(j%4<2)for(const i of[l,e-1])dot(c,'#7d8896',i,j);
  for(const i of[l-1,e-2])for(const j of[y,b-2]){dot(c,P.k,i,j,3,7);dot(c,'#c9a26d',i,j,2,6)}
 }}
