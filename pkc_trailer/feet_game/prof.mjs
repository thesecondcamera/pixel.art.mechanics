import {CIRCUITS} from '/home/user/sito/src/game/sim.js'; import fs from 'fs';
const C=CIRCUITS.piston,{DX,DZ}=C.track,N=C.N; const h=i=>Math.atan2(DX[(i%N+N)%N],DZ[(i%N+N)%N]),wr=a=>Math.atan2(Math.sin(a),Math.cos(a));
const k=[];for(let i=0;i<N;i++){let d=0;for(let j=-4;j<4;j++)d+=wr(h(i+j+1)-h(i+j));k.push(d/20)}
const v=k.map(c=>Math.min(36,Math.sqrt(19/Math.max(Math.abs(c),1e-4))));
for(let p=0;p<2;p++){for(let i=2*N;i>0;i--){const a=i%N,b=(i+1)%N;v[a]=Math.min(v[a],Math.sqrt(v[b]**2+2*19*2.5))}for(let i=0;i<2*N;i++){const a=i%N,b=(i+1)%N;v[b]=Math.min(v[b],Math.sqrt(v[a]**2+2*11*2.5))}}
let t=0;const T=[],ev=[];let st=null;for(let i=0;i<N;i++){T.push(t);const a=(v[(i+1)%N]**2-v[i]**2)/5,s=a<-6?'B':'G';if(s!==st&&s==='B')ev.push([i,+t.toFixed(2),+v[i].toFixed(0)]);st=s;t+=2.5/v[i]}
fs.writeFileSync('prof.json',JSON.stringify({T,v,k}));console.log(JSON.stringify(ev.filter(e=>e[0]>840)));
