const fs=require('fs'),{S}=require('./mk.cjs');const up=(d,h,l,f)=>`const k=g.kart.position,y=g.yaw;g.cam.position.set(k.x+Math.sin(y)*${d},k.y+${h},k.z+Math.cos(y)*${d});g.cam.lookAt(k.x-Math.sin(y)*8,k.y+${l},k.z-Math.cos(y)*8);g.cam.fov=${f};g.cam.userData.shift=[0,0];`;
const F=(o,tr,t0,d,x={})=>S({track:tr,fps:30,t0,d,out:'f/'+o,...x});
fs.writeFileSync('J_x.json',JSON.stringify([F('p_vill','piston',3.0,2.2)]));fs.writeFileSync('J_y.json',JSON.stringify([F('o_zeus2','olympus',12.35,2.1,{cam:up(6,1.6,4,70)})]));
