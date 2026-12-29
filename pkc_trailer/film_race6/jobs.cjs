const fs=require('fs'),{S,blue,props}=require('./mk.cjs');const T=process.argv[2]==='test';
const up="const k=g.kart.position,y=g.yaw;g.cam.position.set(k.x+Math.sin(y)*5,k.y+.6,k.z+Math.cos(y)*5);g.cam.lookAt(k.x-Math.sin(y)*8,k.y+5,k.z-Math.cos(y)*8);g.cam.fov=82;g.cam.userData.shift=[0,0];";
const fr=(a,h=.85,d=4.6)=>`const k=g.kart.position,a=g.yaw+Math.PI+${a};g.cam.position.set(k.x+Math.sin(a)*${d},k.y+${h},k.z+Math.cos(a)*${d});g.cam.lookAt(k.x,k.y+1.35,k.z);g.cam.fov=64;g.cam.userData.shift=[0,0];`;
const joust=`if(u===0)PU.uTime.value=112.55;g.cam.position.set(6.4-u*.5,GROUND(6,449)+2.0,449-u*1.2);g.cam.lookAt(-.4,GROUND(0,438)+1.7,437.5);g.cam.fov=50;g.cam.userData.shift=[0,0];`;
const pull=`const c=g.cam,n=g.world.air;n.to.fog=n.now.fog=.00085+(.00010-.00085)*Math.min(1,u/.7);n.apply();c.far=3000;const q0=c.quaternion.clone(),p0=c.position.clone(),e=Math.min(1,u/1.2),s=e*e*(3-2*e),H=1080-Math.max(0,u-1.2)*22;const h=Math.exp(Math.log(p0.y+3)*(1-s)+Math.log(H+3)*s)-3,w=Math.pow(Math.max(0,(h-p0.y)/(H-p0.y)),.55);const M=new THREE.Matrix4().lookAt(new THREE.Vector3(0,1,0),new THREE.Vector3(0,0,0),new THREE.Vector3(0,0,-1));const q1=new THREE.Quaternion().setFromRotationMatrix(M);c.quaternion.copy(q0).slerp(q1,Math.min(1,s*1.5));c.position.set(p0.x*(1-w),h,p0.z*(1-w)+68.7*w);c.fov=74+(60-74)*s;c.userData.shift=[0,.16*(1-s)];window.NOSPEED=u>.35;`;
const P=(o,t0,d,x={})=>S({track:'piston',fps:60,t0,d,out:'f/'+o,...x}),N=(o,t0,d,x={})=>S({track:'neon',fps:60,t0,d,out:'f/'+o,...x});
const strip={h:432};
const J={p1:[P('a1',47.8,.72),P('v1',5.0,.64),P('a3',21.3,.62,{weather:'rain'})],
p2:[P('joust',1,2.12,{cam:joust})], p3:[P('pull',5.7,4.36,{cam:pull})],
p5:[P('g',1.6,2.24,{cam:fr(.5,.9,4.8)})], p6:[P('sp',14,7.42,{...strip})],
n1:[N('a2',5.6,.62),N('a4',26.42,.8),N('d2',8.4,.67)], n2:[N('d3',9.1,1.30,{cam:up}),N('d4',50.5,1.82,{cam:fr(.42)})], n3:[N('sn',20,7.42,{...strip})],
m1:[S({track:'monza',fps:60,look:'pixel',t0:29,d:7.42,out:'f/sm',...strip})],
b1:[P('b1',1,.94,{cam:blue()}),P('d1',1,.96,{cam:blue()}),P('h',1,4.2,{cam:blue('',props+"dr(B.pan,1.42,-5.4,4.6,-13,.62,9);dr(B.pen,2.18,5.7,4.4,-12,.62,9);dr(B.moon,2.92,.6,10.6,-34,1.35,9);const z=Math.max(0,u-3.45);c.fov=64+z*z*40;c.position.z=6.6-z*1.5;")})]};
// halves of the long top view

J.b2=[J.b1.pop()];J.b2[0].out='f/h2';if(!T)for(const k in J)if(k!=='b2')delete J[k];for(const [k,v] of Object.entries(J)){for(const j of v){j.name=undefined;j.name='your name';if(T){const n=Math.round(j.d*60);j.only=[1,n>>1,n-2]}}fs.writeFileSync(`j_${k}.json`,JSON.stringify(v))}
