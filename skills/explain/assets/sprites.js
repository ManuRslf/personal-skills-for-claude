// The small drawings that move: chef, character, boat, tree, fog. One letter is one pixel in the colour of P.
const P={k:'#2b2540',w:'#ffffff',l:'#d3dbea',s:'#f8cda6',d:'#e0a27c',r:'#dc4b3e',b:'#3d74cf',B:'#2c559c',n:'#8a5632',N:'#5f3a22',m:'#59647a',M:'#8b98b0',y:'#ffd24a',o:'#f58b2c',h:'#5b3a27',p:'#3b4768',c:'#fff1d6',C:'#e9cfa2',g:'#5fb765',G:'#3f8f4c',e:'#ffe58a'};
const CHEF=`....kkkkkkk.....
...kwwwwwwwk....
..kwwwwwwwwwk...
..kwwwwwwwwwk...
..kwlwwlwwlwk...
...kwwwwwwwk....
...klllllllk....
...ksssssssk....
...ksskssksk....
...ksskssksk....
...kdhhshhdk....
....khhhhhk.....
...krrrrrrrk....
..kwwwrrwwwwk...
.kwwwwwwwwwwwk..
.kwwkwwwwkwwwk..
.kwwwwwwwwwwwk..
.kwwkwwwwkwwwk..
..kwwwwwwwwwk...
..kkkkkkkkkkk...
...kppk.kppk....
...knnk.knnk....`,
BLINK=[8,9],
POTS=`...kkkkkkkkkkkkkk...
..koooyoooooooooyk..
.kMkkkkkkkkkkkkkkMk.
kkMmmmmmmmmmmmmmmMkk
k.kMMmmmmmmmmmmmmk.k
kkkMMmmmmmmmmmmmmkkk
..kMmmmmmmmmmmmmmk..
..kMmmmmmmmmmmmmmk..
...kmmmmmmmmmmmmk...
....kkkkkkkkkkkk....`,
F1=`...y....o....y..
..yoy..oyo..yoy.
.oyyo.oyeyo.oyyo
.oeyo.oyeeo.oyeo
nnnnnnnnnnnnnnnn
.NNN..NNNN..NNN.`,F2=`..o....y.....o..
.oyo..yoy...oyo.
.oyyo.oyyo.oyyo.
.oeeo.oeeyo.oeyo
nnnnnnnnnnnnnnnn
.NNN..NNNN..NNN.`,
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
BOAT=`k..................k
knnnnnnnnnnnnnnnnnnk
.knNNNNNNNNNNNNNNnk.
..kkkkkkkkkkkkkkkk..`,
TREE=`...kkkk...
..kggggk..
.kgggggGk.
kgggeggGGk
kggggggGGk
kgggggGGGk
.kggGGGGk.
..kkkkkk..
....kn....
....kn....`;
function put(c,s,x,y,flip){s.split('\n').forEach((r,j)=>{for(let i=0;i<r.length;i++){const q=P[r[i]];if(q){c.fillStyle=q;c.fillRect(x+(flip?r.length-1-i:i),y+j,1,1)}}})}
const dot=(c,q,x,y,w=1,h=1)=>{c.fillStyle=q;c.fillRect(Math.round(x),Math.round(y),w,h)};
const rnd=(a,b=0)=>{let h=(a*374761393+b*668265263)|0;h=Math.imul(h^(h>>>13),1274126177);return((h^(h>>>16))>>>0)/4294967296};
function line(c,q,x0,y0,x1,y1,w=1){const n=Math.max(Math.abs(x1-x0),Math.abs(y1-y0))|0||1;for(let i=0;i<=n;i++)dot(c,q,x0+(x1-x0)*i/n,y0+(y1-y0)*i/n,w,w)}
// the chef stirs: the ladle goes round, the fire flickers, steam rises
function chef(c,x,base,t){const f=t/110,a=f*.55,bob=Math.sin(a)>.6?1:0,px=x-1,py=base-17;put(c,(f|0)%4<2?F1:F2,px+2,base-6);
 const cx=x-19,cy=base-23+bob;put(c,CHEF,cx,cy);if((t/2600%1)<.05){dot(c,P.s,cx+6,cy+8,1,1);dot(c,P.s,cx+9,cy+8,1,1)}
 const sx=px+10+Math.cos(a)*5,sy=py+1+Math.sin(a)*1.2,hx=cx+17+Math.cos(a)*2.4,hy=cy+10+Math.sin(a)*1.4;put(c,POTS,px,py);
 line(c,P.N,hx,hy-2,sx,sy,1);line(c,P.n,hx+1,hy-2,sx+1,sy,1);dot(c,'#ffb45e',sx-1,sy,4,1);
 line(c,P.k,cx+11,cy+14,hx-1,hy+1,3);line(c,P.w,cx+11,cy+14,hx-1,hy,2);dot(c,P.k,hx-1,hy-1,4,4);dot(c,P.s,hx,hy,2,2);
 for(let i=0;i<3;i++){const u=(t/1900+i/3)%1,s=Math.sin(u*7+i*2)*2.2;c.globalAlpha=(1-u)*.85;dot(c,'#fff',px+5+i*4+s,py-3-u*15,2+(u>.4),2+(u>.4));c.globalAlpha=1}
 const b=(t/700)%1;if(b<.5)dot(c,'#ffe0a0',px+4+((t/700|0)*5)%11,py+1)}
function fog(c,x,y,w,t,seed){c.globalAlpha=.55;for(let i=0;i<4;i++){const u=((t/16000+rnd(seed,i))%1),px=x-w/2+u*w-6,py=y+8+i*8;dot(c,'#fff',px,py,14,3);dot(c,'#fff',px+3,py-1,8,5)}c.globalAlpha=1}
const GR={built:['#b6ecae','#9add93','#cdf5c5','#6dbb6c'],cooking:['#ffd793','#f7c272','#ffe6b7','#dd9a44'],planned:['#d2d7dd','#c0c7cf','#e1e5e9','#98a2ad']};
function isle(c,f,seed,H=48){const W=f.w;const x0=f.x,y0=f.y+(H-9)/2,a=W/2,b=(H-9)/2,g=GR[f.st],into=(x,y)=>{const dx=(x-x0)/a,dy=(y-y0)/b,an=Math.atan2(dy,dx),n=.09*Math.sin(an*3+seed)+.06*Math.sin(an*7+seed*2);return Math.abs(dx)**2.7+Math.abs(dy)**2.7<.9+n};
 const near=(x,y,r)=>{for(const[i,j]of[[r,0],[-r,0],[0,r],[0,-r],[r*.7,r*.7],[-r*.7,r*.7],[r*.7,-r*.7],[-r*.7,-r*.7]])if(land(x+i,y+j))return 1},land=(x,y)=>into(x,y)||into(x,y-4)||into(x,y-8);
 for(let y=f.y-8;y<f.y+H+9;y++)for(let x=x0-a-8;x<x0+a+9;x++){x=Math.round(x);if(into(x,y)){const r=rnd(x+seed*99,y);dot(c,!into(x,y-1)?g[2]:!into(x,y+1)?g[3]:r<.05?g[1]:r>.965?g[2]:g[0],x,y)}
  else if(into(x,y-4)||into(x,y-8)||into(x,y-2)||into(x,y-6)){const st=f.st=='planned';let k=1;while(!into(x,y-k))k++;dot(c,k>6?(st?'#6f7985':'#8a5f3d'):rnd(x>>1,y>>1)<.25?(st?'#8b95a0':'#b07f52'):(st?'#a3acb6':'#c9976a'),x,y)}
  else if(near(x,y,2))dot(c,'#e4f7fc',x,y);else if(near(x,y,6))dot(c,'#79c8e4',x,y)}}
