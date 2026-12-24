// Every place is drawn once with plain fills; x=0 is the middle, y=0 the ground, up is negative.
// The dark outline, the dotted "planned" version and the half-built "cooking" version are made from that one drawing.
const BOOKS=['#dc4b3e','#3d74cf','#ffd24a','#5fb765','#b77ad0'];
const tri=(r,q,x,y,w,h,step=1)=>{for(let j=0;j<h;j++){const i=Math.round(j*step);if(w-2*i>0)r(typeof q=='function'?q(j):q,x+i,y-j,w-2*i,1)}};
const disc=(r,q,x,y,n)=>{for(let j=-n;j<=n;j++){const w=Math.round(Math.sqrt((n+.4)**2-j*j));r(q,x-w,y+j,2*w+1,1)}};
const pane=(r,x,y,w=4,h=4)=>{r(P.k,x-1,y-1,w+2,h+2);r('#ffe58a',x,y,w,h);r('#fff8d8',x,y,w>>1,1)};
const door=(r,x,h=7,w=4)=>{r(P.k,x-1,-h-1,w+2,h+1);r(P.n,x,-h,w,h);r(P.y,x+w-1,-(h>>1))};
const cottage=(r,x,w,h,roof,dark,rh=7)=>{r(P.c,x,-h,w,h);r(P.C,x,-h,w,2);tri(r,j=>j%3==2?dark:roof,x-2,-h,w+4,rh);r(P.k,x-2,-h+1,w+4,1)};
const PLACES={
town:['Village square','where everything starts',r=>{
  cottage(r,-47,17,9,'#e0695a','#b84a40');door(r,-37);pane(r,-44,-6);
  cottage(r,-27,14,12,'#5d8fd8','#4470b4');door(r,-24);pane(r,-18,-8,3,4);
  r('#f3e3c3',-9,-22,18,22);r(P.C,-9,-22,18,2);tri(r,j=>j%3==2?'#33827a':'#4aa79a',-11,-22,22,9);r(P.k,-11,-21,22,1);r(P.k,0,-37,1,7);r(P.r,1,-37,6,3);
  disc(r,P.k,0,-15,4);disc(r,'#ffffff',0,-15,3);r(P.k,0,-17,1,3);r(P.k,0,-15,3,1);door(r,-3,7,6);
  cottage(r,14,15,10,'#e79a3c','#c0761f');door(r,17);pane(r,23,-7);
  cottage(r,33,13,8,'#b77ad0','#9159aa');door(r,40,6,3);pane(r,35,-5,3,3)},
  (c,x,b,t)=>{// a fountain in front of the town hall
    dot(c,P.k,x-10,b+4,15,5);dot(c,'#c9cfdb',x-9,b+3,13,5);dot(c,'#5fb9e0',x-8,b+4,11,2);dot(c,'#c9cfdb',x-3,b-1,2,5);
    for(let i=0;i<6;i++){const u=(t/900+i/6)%1,s=i%2?1:-1;dot(c,'#e4f7fc',x-2+s*u*4,b-2-Math.sin(u*3.14)*4+u*5,1,1)}}],
laboratory:['Laboratory','where things are tested',r=>{
  r('#eef3f8',-17,-14,34,14);r('#c4d2df',-17,-14,34,2);r('#6f93b0',-19,-17,38,3);pane(r,-14,-9,6,4);pane(r,9,-9,6,4);door(r,-2);
  for(let j=0;j<12;j++){const w=16-Math.round(j*1.05);r(j<7?'#66cf72':'#dff3f7',-9-(w>>1),-18-j,w,1)}r('#dff3f7',-11,-34,4,5);r(P.M,-12,-35,6,1);r('#b6f0bd',-13,-21,2,3);
  disc(r,'#dff3f7',9,-23,5);for(let j=0;j<5;j++){const w=Math.round(Math.sqrt(29-j*j));r('#f08ab8',9-w,-23+j,2*w+1,1)}r('#dff3f7',8,-33,3,6);r(P.M,7,-34,5,1);r('#ffd0e4',6,-22,1,3)},
  (c,x,b,t)=>{for(let i=0;i<3;i++){const u=(t/1700+i/3)%1;c.globalAlpha=1-u;dot(c,'#66cf72',x-10+Math.sin(u*6+i)*2,b-36-u*11,2,2);const v=(t/2100+i/3)%1;c.globalAlpha=1-v;dot(c,'#f08ab8',x+9+Math.sin(v*6+i)*2,b-35-v*9,2,2)}c.globalAlpha=1}],
library:['Library','where you look things up',r=>{
  r(P.c,-18,-15,36,15);r(P.C,-18,-15,36,2);for(const x of[-15,5]){r(P.k,x-1,-13,12,12);r(P.n,x,-12,10,10);for(let i=0;i<10;i++){r(BOOKS[(i*3+x+15)%5],x+i,-11,1,4);r(BOOKS[(i*2+x+18)%5],x+i,-6,1,4)}}door(r,-2,8);
  for(let i=0;i<19;i++){const h=Math.round(3*Math.sin((i+2)/21*3.14));for(const x of[-1-i,1+i]){r('#b84a40',x,-18-h,1,3);r('#ffffff',x,-25-h,1,7);if(i>2&&i<16){r('#9fb0c6',x,-23-h);r('#9fb0c6',x,-21-h)}}}r('#b84a40',0,-24,1,9)}],
training:['Training ground','where you practice',r=>{
  r('#d9b27a',-22,-2,44,3);r(P.n,-15,-9,2,8);r(P.n,-5,-9,2,8);disc(r,P.r,-10,-14,8);disc(r,'#fff',-10,-14,6);disc(r,P.r,-10,-14,4);disc(r,P.y,-10,-14,2);r(P.N,-10,-14,9,1);r('#fff',-3,-15,3,1);r('#fff',-3,-13,3,1);
  r(P.n,11,-9,3,8);r(P.n,3,-16,19,2);r('#e9c46a',7,-18,11,10);r('#c99b3e',7,-10,11,1);r('#c99b3e',12,-18,1,8);r(P.r,7,-14,11,2);disc(r,'#f3dc93',12,-23,4);r(P.k,10,-24);r(P.k,14,-24);r(P.k,11,-21,3,1)}],
school:['School','where you answer questions and learn',r=>{
  r('#d9795f',-20,-14,40,14);r('#c0634b',-20,-14,40,1);for(let j=0;j<3;j++)for(let i=0;i<8;i++)r('#c0634b',-19+i*5+(j%2)*2,-10+j*4,2,1);r('#4aa79a',-22,-18,44,4);r('#33827a',-22,-15,44,1);
  r('#e58d70',-7,-25,14,25);tri(r,j=>j%3==2?'#33827a':'#4aa79a',-9,-25,18,8);r(P.k,-9,-24,18,1);r(P.k,-7,-14,1,14);r(P.k,6,-14,1,14);r(P.k,0,-37,1,6);r(P.y,1,-37,6,3);
  disc(r,P.k,0,-17,4);disc(r,'#fff',0,-17,3);r(P.k,0,-19,1,3);r(P.k,0,-17,2,1);door(r,-3,8,6);for(const x of[-18,-12,9,15])pane(r,x,-10,3,5)}],
studio:['Studio','where you write and draw',r=>{
  cottage(r,-20,24,12,'#b77ad0','#9159aa',9);r(P.k,-17,-11,12,10);r('#fff',-16,-10,10,8);[[0,3],[1,2],[2,2],[3,3],[4,4],[5,4],[6,3],[7,2]].forEach(([x,y])=>r('#3d74cf',-15+x,-10+y));r('#3d74cf',-14,-4,6,1);door(r,-2,8);
  r('#f7c93f',10,-27,7,22);r('#ffe07a',10,-27,2,22);r('#d99a1c',15,-27,2,22);r(P.M,10,-5,7,2);r('#f08ab8',10,-3,7,3);r(P.s,10,-29,7,2);r(P.s,11,-31,5,2);r(P.s,12,-33,3,2);r(P.k,13,-35,1,2);r(P.k,12,-33,3,1)}],
tower:['Tower','where you see how far you have come',r=>{
  r('#cdd3de',-14,-29,16,29);r('#adb6c6',-2,-29,4,29);for(const y of[-8,-15,-22])r('#7f8ba1',-14,y,16,1);r('#cdd3de',-16,-33,20,4);r('#7f8ba1',-16,-30,20,1);for(const x of[-16,-10,-4,1])r('#cdd3de',x,-36,3,3);
  for(const y of[-13,-20,-27])pane(r,-8,y,3,3);door(r,-8,5);r(P.k,-6,-44,1,11);r(P.r,-5,-44,8,4);
  r('#c9cfdb',7,-6,6,6);r(P.y,13,-10,6,10);r('#d58a4a',19,-4,6,4);r(P.k,12,-6,1,6);r(P.k,19,-10,1,10);r('#ffb400',14,-17,4,4);r('#ffb400',13,-17,6,2);r('#ffb400',15,-13,2,2);r('#ffb400',14,-11,4,1)}],
camp:['Camp','where your work waits for you',r=>{
  for(let j=0;j<19;j++){const w=17-Math.round(j*.88);r((j/3|0)%2?'#f3b06a':'#ea8a3a',-9-w,-1-j,2*w+1,1)}for(let j=0;j<13;j++){const w=6-Math.round(j*.48);r(P.p,-9-w,-1-j,2*w+1,1)}r(P.n,-9,-23,1,4);
  r(P.n,5,-2,17,2);r(P.N,7,-2,3,2);r(P.N,17,-2,3,2);tri(r,j=>j<3?P.o:P.y,8,-3,11,6)},
  (c,x,b,t)=>{const f=(t/140|0)%3;dot(c,'#fff1a8',x+11+f,b-6-f,2,3+f);dot(c,P.o,x+9+f*3,b-8-f,2,2);dot(c,P.y,x+16-f*2,b-7,2,2);for(let i=0;i<2;i++){const u=(t/2600+i/2)%1;c.globalAlpha=(1-u)*.7;dot(c,'#fff',x+13+Math.sin(u*5+i)*2,b-11-u*14,2,2)}c.globalAlpha=1}],
lighthouse:['Lighthouse','where the light changes',r=>{
  r('#98a2ad',-16,-3,32,3);r('#7f8ba1',-12,-5,8,2);cottage(r,5,13,7,'#5d8fd8','#4470b4',6);door(r,9,5,3);
  for(let j=0;j<26;j++){const w=6-Math.round(j*.08);r((j/6|0)%2?'#fff':P.r,-5-w,-3-j,2*w+1,1)}r(P.k,-6,-8,3,5);r(P.m,-13,-31,17,2);r('#ffe58a',-9,-37,9,6);r(P.k,-5,-37,1,6);tri(r,P.r,-11,-38,13,5)},
  (c,x,b,t)=>{const day=(t/8000|0)%2;c.globalAlpha=.42;for(let i=0;i<18;i++){const h=2+i*.45;dot(c,'#fff2a8',day?x-10-i:x-1+i,b-35-h/2,1,h)}c.globalAlpha=1;
    if(day){for(let j=-3;j<=3;j++)dot(c,P.y,x-31-Math.round(Math.sqrt(10-j*j)),b-36+j,2*Math.round(Math.sqrt(10-j*j))+1,1);[[0,-6],[0,6],[-6,0],[6,0],[4,4],[-4,4],[4,-4],[-4,-4]].forEach(([i,j])=>dot(c,P.o,x-31+i,b-36+j))}
    else for(let j=-4;j<=4;j++)for(let i=-4;i<=4;i++)if(i*i+j*j<18&&(i-2.5)**2+(j+1)**2>11)dot(c,'#fffbe0',x+23+i,b-36+j)}],
storehouse:['Locked storehouse','where the content is kept',r=>{
  r('#b5653f',-17,-16,34,16);for(let i=-13;i<17;i+=4)r('#98502f',i,-16,1,16);r('#7a3f2b',-20,-19,40,4);tri(r,j=>j%3==2?'#5f3a22':'#8a5632',-17,-20,34,7,1.2);
  r(P.k,-11,-13,22,13);r('#dba76c',-10,-12,20,12);r('#a8703f',0,-12,1,12);r('#a8703f',-10,-7,20,1);
  r(P.k,-4,-14,9,6);r(P.M,-3,-13,7,5);r('#dba76c',-1,-11,3,3);r(P.k,-5,-9,11,8);r(P.y,-4,-8,9,6);r('#fff2a8',-4,-8,9,1);r(P.k,0,-6,1,3);
  r('#dba76c',19,-8,8,8);r('#a8703f',19,-8,8,1);r('#a8703f',19,-4,8,1);r('#dba76c',-26,-6,7,6);r('#a8703f',-26,-3,7,1)}],
courthouse:['Courthouse','where the rules are',r=>{
  r('#dfe4ec',-22,-2,44,2);r('#eef1f6',-20,-4,40,2);r('#9aa6b8',-16,-18,32,14);door(r,-2,10,5);for(const x of[-17,-9,6,14]){r('#ffffff',x,-18,4,14);r('#cfd6e2',x+3,-18,1,14)}
  r('#eef1f6',-20,-22,40,4);r('#b9c2d0',-20,-19,40,1);tri(r,'#ffffff',-20,-23,40,9,2);const g='#c98a10';r(g,0,-30,1,7);r(g,-2,-24,5,1);r(g,-6,-29,13,1);for(const x of[-6,5]){r(g,x-1,-27);r(g,x+2,-27);r(g,x,-28,2,1);r(g,x-2,-26,6,1);r(g,x-1,-25,4,1)}}],
launchpad:['Launch pad','where it goes out to the world',r=>{
  r('#8b98b0',-14,-2,30,2);r('#59647a',-9,-4,14,2);r(P.r,-10,-13,4,9);r(P.r,3,-13,4,9);r('#fff',-6,-28,10,23);r('#d3dbea',1,-28,3,23);r(P.r,-6,-10,10,2);tri(r,P.r,-6,-29,10,9,.55);disc(r,P.k,-1,-21,3);disc(r,'#8fd3ec',-1,-21,2);r(P.m,-4,-6,6,2);
  r('#c97a12',9,-32,2,30);r('#c97a12',15,-32,2,30);for(let y=-31;y<-3;y+=6){r('#e79a3c',11,y,4,1);for(let i=0;i<4;i++)r('#e79a3c',11+i,y+1+i)}r('#c97a12',4,-26,5,1);r('#c97a12',4,-15,5,1)}],
stage:['Concert stage','where you listen',r=>{
  r(P.n,-20,-5,40,5);r('#dba76c',-20,-5,40,1);for(let j=0;j<20;j++){const w=Math.round(18*Math.sqrt(1-(j/21)**2));r('#8d63b8',-w,-6-j,2*w+1,1);if(w>5)r('#5e4387',-w+4,-6-j,2*w-7,1)}
  r('#3b4768',-20,-17,8,12);disc(r,'#8b98b0',-16,-9,2);r('#8b98b0',-17,-15,3,2);r('#3b4768',12,-17,8,12);disc(r,'#8b98b0',16,-9,2);r('#8b98b0',15,-15,3,2);r(P.y,-1,-20,2,11);r(P.y,-1,-20,7,2);r(P.y,5,-20,2,9);r(P.y,-4,-11,4,3);r(P.y,2,-12,4,3)}],
bank:['Bank','where the money goes',r=>{
  r('#dfe4ec',-20,-2,40,2);r('#d8c9a6',-17,-17,34,15);r('#b9a67c',-17,-17,34,2);for(const x of[-16,-10,7,13]){r('#fff6e0',x,-15,4,13);r('#d8c9a6',x+3,-15,1,13)}r('#8f7a4e',-20,-20,40,3);r('#b9a67c',-18,-22,36,2);
  disc(r,P.k,0,-7,5);disc(r,'#8b98b0',0,-7,4);disc(r,'#cdd3de',0,-7,2);r(P.k,0,-10,1,7);r(P.k,-3,-7,7,1);
  disc(r,'#e0a21a',0,-30,8);disc(r,P.y,0,-30,6);r('#e0a21a',-1,-34,3,9);r('#e0a21a',-3,-33,6,2);r('#e0a21a',-3,-30,7,2);r('#e0a21a',-2,-27,6,2);
  for(let i=0;i<3;i++){r(P.y,22,-3-i*3,7,2);r('#c98a10',22,-1-i*3,7,1)}}],
postoffice:['Post office','where messages leave and arrive',r=>{
  r('#f6d860',-18,-14,30,14);r('#d9b63a',-18,-14,30,2);r('#3d74cf',-20,-17,34,3);r('#2c559c',-20,-15,34,1);door(r,-5,8);pane(r,-15,-10,6,4);pane(r,3,-10,6,4);
  r('#d3dbea',-15,-33,24,16);r('#fff',-14,-32,22,14);for(let i=0;i<11;i++){r('#8b98b0',-14+i,-32+Math.round(i*.75),1,1);r('#8b98b0',7-i,-32+Math.round(i*.75),1,1)}disc(r,P.r,-3,-23,2);
  r(P.n,20,-5,2,5);r(P.r,16,-14,10,9);r('#b84a40',16,-14,10,2);r(P.k,18,-10,6,1);r(P.y,26,-16,1,5);r(P.y,26,-16,3,2)}],
gate:['Gate','where people come in',r=>{
  for(const x of[-22,11]){r('#aab3c4',x,-24,11,24);r('#cdd3de',x,-24,8,24);for(const u of[0,4,8])r('#cdd3de',x+u,-27,3,3);for(let j=0;j<4;j++)r('#8b98b0',x+1+(j%2)*4,-20+j*5,4,1);r(P.k,x+4,-15,2,5)}
  r('#8b98b0',-11,-22,22,5);r('#aab3c4',-11,-23,22,2);r(P.n,-11,-17,22,17);for(let i=-9;i<11;i+=4)r(P.N,i,-17,1,17);r(P.k,0,-17,1,17);r('#59647a',-11,-13,22,1);r('#59647a',-11,-5,22,1);
  disc(r,P.y,-2,-9,3);r(P.k,-2,-10,1,2);r(P.y,1,-9,8,2);r(P.y,5,-7,1,2);r(P.y,8,-7,1,3);r(P.k,-17,-34,1,7);r(P.r,-16,-34,5,3);r(P.k,16,-34,1,7);r(P.r,17,-34,5,3)}],
factory:['Factory','where work is done by itself',r=>{
  r('#c98f7a',-20,-14,40,14);r('#a86f5b',-20,-14,40,1);for(let k=0;k<3;k++)for(let j=0;j<8;j++){r('#8b98b0',-20+k*11,-14-j,11-Math.round(j*1.2),1);r('#8fd3ec',-20+k*11,-14-j,2,1)}
  for(const x of[14,20]){r('#b84a40',x,-31,5,31);r('#fff1d6',x,-29,5,3);r('#8e372f',x+4,-31,1,31)}pane(r,-17,-9,5,4);door(r,7,9,5);},
  (c,x,b,t)=>{const a=t/700,X=x-4,Y=b-7;for(let i=0;i<8;i++){const q=a+i*Math.PI/4;dot(c,P.k,X+Math.cos(q)*6-1,Y+Math.sin(q)*6-1,3,3)}disc((q,u,v,w,h)=>dot(c,q,u,v,w,h),P.k,X,Y,5);disc((q,u,v,w,h)=>dot(c,q,u,v,w,h),P.y,X,Y,4);for(let i=0;i<8;i++){const q=a+i*Math.PI/4;dot(c,P.y,X+Math.cos(q)*5,Y+Math.sin(q)*5)}disc((q,u,v,w,h)=>dot(c,q,u,v,w,h),P.k,X,Y,1);
    for(let i=0;i<4;i++){const u=(t/2600+i/4)%1;c.globalAlpha=(1-u)*.8;dot(c,'#fff',x+15+(i%2)*6+Math.sin(u*5+i)*2+u*4,b-33-u*13,3,3)}c.globalAlpha=1}],
observatory:['Observatory','where you look ahead',r=>{
  r('#cdd3de',-17,-13,34,13);r('#adb6c6',-17,-13,34,2);door(r,-2,8);pane(r,-13,-9,5,4);pane(r,9,-9,5,4);
  for(let j=0;j<15;j++){const w=Math.round(16*Math.sqrt(1-(j/15.5)**2));r(j%5==4?'#4470b4':'#5d8fd8',-w,-14-j,2*w+1,1)}
  for(let i=0;i<11;i++)r(P.p,-1+i,-17-i,8,2);for(let i=0;i<17;i++)r(i>13?P.y:i%8==7?'#adb6c6':'#eef1f6',2+i,-19-i,6,5)},
  (c,x,b,t)=>[[-19,-36],[-9,-41],[2,-38],[-24,-25],[9,-44]].forEach(([u,v],i)=>{c.globalAlpha=.35+.65*Math.abs(Math.sin(t/900+i*1.7));dot(c,'#fffbe0',x+u-1,b+v,3,1);dot(c,'#fffbe0',x+u,b+v-1,1,3);c.globalAlpha=1})],
signpost:['Signpost','where places and maps are',r=>{
  r(P.n,-20,-9,3,9);r(P.n,2,-9,3,9);r('#fff1d6',-23,-29,31,21);r('#e9cfa2',-13,-29,10,21);r('#9add93',-21,-27,8,7);r('#7fcf78',-6,-17,12,7);r('#9add93',-12,-13,7,4);
  for(let i=0;i<31;i++)r('#5fb9e0',-23+i,-20+Math.round(3*Math.sin(i/4)),1,2);for(let i=0;i<5;i++)r(P.r,-19+i*3,-12-(i>2?i-2:0),2,1);
  disc(r,P.r,2,-33,5);tri((q,x,y,w,h)=>r(q,x,-28-(y+28)+2,w,h),P.r,-2,-28,9,6,.9);disc(r,'#fff',2,-33,2);
  r(P.n,17,-28,3,28);r('#dba76c',13,-26,14,5);r('#dba76c',27,-25,1,3);r('#a8703f',13,-22,14,1);r(P.y,10,-18,14,5);r(P.y,9,-17,1,3);r('#d99a1c',10,-14,14,1)}],
clocktower:['Clock tower','where dates and times are',r=>{
  r('#c0634b',-14,-4,20,4);r('#d9795f',-12,-31,16,28);for(let j=0;j<4;j++)for(let i=0;i<3;i++)r('#c0634b',-11+i*5+(j%2)*2,-12+j*3,3,1);r('#fff1d6',-14,-32,20,2);
  tri(r,j=>j%3==2?'#33827a':'#4aa79a',-14,-33,20,10);disc(r,P.k,-4,-22,7);disc(r,'#fff',-4,-22,6);for(const[x,y]of[[-4,-27],[-4,-17],[-9,-22],[1,-22]])r(P.M,x,y);r(P.k,-4,-26,1,5);r(P.k,-4,-22,4,1);door(r,-6,7);
  r('#fff',11,-15,15,15);r(P.r,11,-15,15,4);r(P.k,14,-17,1,3);r(P.k,22,-17,1,3);for(let j=0;j<3;j++)for(let i=0;i<4;i++)r(i==2&&j==1?P.r:'#b9c4d2',13+i*3,-9+j*3,2,2)},
  (c,x,b,t)=>{const m=t/2500,h=m/12;disc((q,u,v,w,z)=>dot(c,q,u,v,w,z),'#fff',x-4,b-22,4);line(c,P.k,x-4,b-22,x-4+Math.sin(m)*4,b-22-Math.cos(m)*4);line(c,P.r,x-4,b-22,x-4+Math.sin(h)*2.4,b-22-Math.cos(h)*2.4)}],
workshop:['Workshop','where you set things and find tools',r=>{
  cottage(r,-23,30,14,'#8b98b0','#6d7a92',8);r(P.k,-20,-11,16,11);r('#5a4632',-19,-10,14,10);r('#dba76c',-18,-4,12,2);r(P.n,-17,-2,2,2);r(P.n,-9,-2,2,2);r(P.M,-17,-9,1,4);r(P.r,-14,-9,2,2);r(P.M,-14,-7,1,3);r(P.y,-10,-9,3,2);r(P.n,-9,-7,1,3);
  r('#fff',-2,-11,7,8);for(const[x,y]of[[-1,-9],[1,-6],[3,-8]]){r('#b9c4d2',x,-10,1,6);r(P.b,x-(x<0?0:0),y,1,2)}
  r('#adb6c6',16,-22,6,20);r('#dfe4ec',16,-22,2,20);r('#adb6c6',12,-27,14,6);r('#dfe4ec',12,-27,3,5);r('#adb6c6',12,-33,5,7);r('#dfe4ec',12,-33,2,7);r('#adb6c6',21,-33,5,7);disc(r,'#adb6c6',19,-3,3);r(P.p,18,-4,3,3)}],
bridge:['Bridge','where it meets other programs',r=>{
  for(let x=-26;x<=26;x++){const top=-11-Math.round(6*Math.cos(x/26*1.5)),gap=Math.abs(x)<12?Math.round(Math.sqrt(144-x*x)):0;r('#5fb9e0',x,-2,1,2);if(top+gap<-2)r((x+30)%6?'#c3cad6':'#a4aebf',x,top,1,-gap-top-(gap?0:2)||1);r('#eef1f6',x,top-1,1,2)}
  for(const x of[-23,-1,21]){const y=x==-1?-18:-12;r(P.k,x+1,y-8,1,8);r(P.y,x,y-11,3,3)}},
  (c,x,b,t)=>{for(let i=0;i<5;i++){const u=(t/2600+i/5)%1;dot(c,'#d8f1fa',x-24+u*46,b-1-i%2,4,1)}}],
guardhouse:['Guardhouse','where things are kept safe',r=>{
  r('#cdd3de',-20,-18,40,18);r('#adb6c6',-20,-4,40,4);for(let x=-20;x<20;x+=8)r('#cdd3de',x,-21,4,3);r('#7f8ba1',-20,-18,40,1);for(const x of[-17,13]){r(P.k,x,-13,4,7);r('#ffe58a',x+1,-12,2,5)}
  for(let j=0;j<27;j++){const w=j<15?10:Math.round(10*Math.sqrt(1-((j-14)/13)**2));r('#eef1f6',-w,-31+j,2*w+1,1);if(w>2&&j>1&&j<25)r(P.b,-w+2,-31+j,2*w-3,1);if(w>2&&j>1&&j<25)r(P.B,1,-31+j,w-1,1)}
  for(let i=0;i<4;i++)r('#fff',-5+i,-20+i,2,2);for(let i=0;i<8;i++)r('#fff',-2+i,-17-i,2,2)}],
market:['Market','where you buy and sell',r=>{
  r(P.n,-20,-21,2,21);r(P.n,18,-21,2,21);r('#fff1d6',-18,-19,36,10);r('#dba76c',-21,-9,42,9);r('#a8703f',-21,-9,42,1);for(let x=-17;x<20;x+=6)r('#a8703f',x,-7,1,7);
  for(let i=0;i<11;i++){const q=i%2?'#ffffff':P.r;r(q,-22+i*4,-30,4,9);r(q,-22+i*4+(i%2?0:1),-21,i%2?4:2,2)}r('#fff8e8',-20,-31,40,1);
  for(const[x,q]of[[-15,P.r],[-10,P.r],[-3,P.o],[2,P.o],[9,P.g],[14,P.g]]){disc(r,q,x,-11,2);r('#fff',x-1,-12)}disc(r,P.o,0,-14,2);disc(r,P.r,-12,-14,2);r('#fff',-5,-7,10,5);r(P.k,-3,-5,6,1)}],
gallery:['Gallery','where pictures are',r=>{
  r('#dfe4ec',-22,-2,44,2);r('#f3e3c3',-20,-16,40,14);r('#e0cfa8',-20,-16,40,2);r('#8d63b8',-22,-19,44,4);door(r,-3,10,6);for(const x of[-16,8]){r('#c98a10',x-1,-12,9,8);r(x<0?'#8fd3ec':'#ffd0e4',x,-11,7,6);r(x<0?P.g:P.r,x+(x<0?0:2),-7,x<0?7:3,2)}
  r('#e0a21a',-14,-38,28,18);r(P.y,-14,-38,28,1);r('#8fd3ec',-12,-36,24,14);disc(r,'#fff2a8',6,-32,2);for(let i=0;i<24;i++){const h=3+Math.round(3*Math.sin(i/3.6+1));r('#5fb765',-12+i,-22-h,1,h);if(i>8&&i<20){const m=6-Math.abs(i-14);if(m>0)r('#8b98b0',-12+i,-23-m-2,1,m)}}}],
belfry:['Bell tower','where warnings and reminders come from',r=>{
  r('#98a2ad',-18,-3,36,3);r(P.n,-16,-28,4,25);r(P.n,12,-28,4,25);r('#a8703f',-16,-28,1,25);r('#a8703f',12,-28,1,25);tri(r,j=>j%3==2?'#b84a40':'#e0695a',-20,-28,40,10,1.7);r(P.n,-13,-27,26,3);
  r(P.k,-1,-25,2,2);for(let j=0;j<16;j++){const w=j<3?3+j:j<12?5+Math.round(j*.2):8+(j-12);r('#e0a21a',-w,-23+j,2*w+1,1);r(P.y,-w+1,-23+j,Math.round(w*1.1),1)}r('#c98a10',-11,-7,23,1);disc(r,P.k,0,-5,2)},
  (c,x,b,t)=>{const u=t/3200%1;if(u>.35)return;c.globalAlpha=1-u/.35;for(let k=0;k<2;k++)for(const s of[-1,1])for(let j=-3;j<=3;j++)dot(c,'#fff',x+s*(20+k*4+u*8-Math.abs(j)*.6),b-15+j*(1+k*.4),1,1);c.globalAlpha=1}],
house:['House','a place of its own',r=>{
  r('#b98c74',9,-32,4,12);cottage(r,-15,30,14,'#e0695a','#b84a40',11);door(r,-3,9,5);pane(r,-12,-10,5,5);pane(r,7,-10,5,5);r('#5fb765',-14,-3,7,3);r('#dc4b3e',-13,-4);r('#ffd24a',-10,-4);r('#5fb765',6,-3,7,3);r('#ffd24a',8,-4);r('#dc4b3e',11,-4)}]};
const SW=150,SH=76,SX=75,SY=64,made={};
function sprite(look){if(made[look])return made[look];const mk=()=>{const k=document.createElement('canvas');k.width=SW;k.height=SH;return k},solid=mk(),c=solid.getContext('2d',{willReadFrequently:true});
 PLACES[look][2]((q,x,y,w=1,h=1)=>dot(c,q,SX+x,SY+y,w,h));const a=c.getImageData(0,0,SW,SH).data,on=(x,y)=>x>=0&&y>=0&&x<SW&&y<SH&&a[(y*SW+x)*4+3]>0,edge=[];let top=SH;
 for(let y=0;y<SH;y++)for(let x=0;x<SW;x++){if(on(x,y)){top=Math.min(top,y);continue}if(on(x-1,y)||on(x+1,y)||on(x,y-1)||on(x,y+1))edge.push([x,y])}edge.forEach(([x,y])=>dot(c,P.k,x,y));
 const faint=mk(),g=faint.getContext('2d');g.filter='grayscale(1)';g.globalAlpha=.2;g.drawImage(solid,0,0);g.filter='none';g.globalAlpha=1;edge.forEach(([x,y])=>{if((x+y)%4<2)dot(g,'#6f7b8a',x,y)});
 const half=mk(),h=half.getContext('2d'),cut=Math.round(SY-(SY-top)*.5);h.drawImage(faint,0,0,SW,cut,0,0,SW,cut);h.drawImage(solid,0,cut,SW,SH-cut,0,cut,SW,SH-cut);
 const xs=edge.filter(e=>e[1]>=cut).map(e=>e[0]),l=Math.min(...xs)-2,r=Math.max(...xs)+1;for(const x of[l,r])dot(h,P.n,x,top+4,2,SY-top-4);for(const y of[cut-1,Math.round((cut+top)/2)]){dot(h,P.N,l-1,y+1,r-l+4,1);dot(h,'#dba76c',l-1,y,r-l+4,1)}
 return made[look]={solid,faint,half,w:r-l}}
const place=(c,look,kind,x,b)=>c.drawImage(sprite(look)[kind],Math.round(x)-SX,Math.round(b)-SY);
const alive=(c,look,x,b,t)=>{const f=PLACES[look][3];f&&f(c,Math.round(x),Math.round(b),t)};
