const fs=require('fs');const Y={base:'#FFB000',finish:'gloss',line:'chevron',lineColor:'#E8333A',shape:'none',shapeColor:'#1A1A22',cover:'full',size:2,helmet:'#F4F4F0',helmetDesign:'stripe',helmetColor:'#E8333A',rim:'#F4F4F0',tyre:'none',glow:'none'};
const S=(o)=>({w:1080,h:1920,d:.034,fps:30,name:'your name',kart:Y,...o});
const blue=(show,extra='')=>`const B=window.BB??=BLUE(g,THREE);const k=g.kart;if(k.parent!==B.S){B.S.add(k)}k.position.set(0,.02,0);k.rotation.set(0,0,0);k.visible=true;const v=16;B.gr.position.z=(u*v)%15;B.dash.position.z=(u*v)%6;k.drive(u*v/1.5,0);k.body.rotation.z=0;g.flames.forEach(f=>f.visible=false);B.pan.visible=B.pen.visible=B.moon.visible=false;
const c=g.cam;c.position.set(.0,2.9,6.6);c.lookAt(0,1.5,-9);c.fov=64;c.userData.shift=[0,.10];${extra}
window.DRAW=()=>{const r=g.pixel.r,cv=g.pixel.canvas;c.aspect=j_w/j_h;c.updateProjectionMatrix();c.projectionMatrix.elements[9]=-.10;r.setRenderTarget(null);r.setPixelRatio(1);if(cv.width!==j_w||cv.height!==j_h)r.setSize(j_w,j_h,false);const tm=r.toneMapping,cs=r.outputColorSpace;r.outputColorSpace='srgb';r.setViewport(0,0,j_w,j_h);r.render(B.S,c);r.outputColorSpace=cs};`.replace(/j_w/g,'1080').replace(/j_h/g,'1920');
const props=`const dr=(p,t,x,y,z,s,o)=>{const a=u-t;p.visible=a>0&&a<o;if(!p.visible)return;const f=Math.min(1,a/.16),b=a<.16?0:Math.sin(Math.min(1,(a-.16)/.3)*Math.PI)*.5*Math.exp(-(a-.16)*4);p.position.set(x,y+(1-f*f)*26+b,z);p.scale.setScalar(s)};`;
module.exports={S,Y,blue,props};
if(require.main===module){
const joust=(a)=>`g.cam.position.set(7.2,GROUND(7,447)+1.0,447.5);g.cam.lookAt(0,GROUND(0,439)+2.4,438.5);g.cam.fov=62;g.cam.userData.shift=[0,0];`;
fs.writeFileSync('b_piston.json',JSON.stringify([
 ...[38,44,50,56].map((w,i)=>S({track:'piston',t0:1,warm:10+w,nospeed:1,out:'t/r'+(i+1),cam:joust()})),
 S({track:'piston',t0:1,out:'t/r5',cam:blue()}),S({track:'piston',t0:1,out:'t/r6',cam:blue('',props+"dr(B.pan,-1,-1,8.5,-13,1,9);")}),S({track:'piston',t0:1,out:'t/r7',cam:blue('',props+"dr(B.moon,-1,-1,9.5,-15,1,9);dr(B.pen,-1,6.5,8,-15,.8,9);")})]));
const up="const k=g.kart.position,y=g.yaw;g.cam.position.set(k.x+Math.sin(y)*5,k.y+.6,k.z+Math.cos(y)*5);g.cam.lookAt(k.x-Math.sin(y)*8,k.y+5,k.z-Math.cos(y)*8);g.cam.fov=82;g.cam.userData.shift=[0,0];";
const fr="const k=g.kart.position,a=g.yaw+Math.PI+.42;g.cam.position.set(k.x+Math.sin(a)*4.6,k.y+.85,k.z+Math.cos(a)*4.6);g.cam.lookAt(k.x,k.y+1.35,k.z);g.cam.fov=64;g.cam.userData.shift=[0,0];";
fs.writeFileSync('b_neon.json',JSON.stringify([S({track:'neon',t0:7,out:'t/s1',cam:up}),S({track:'neon',t0:9,out:'t/s2',cam:up}),S({track:'neon',t0:30.5,out:'t/s3',cam:up}),S({track:'neon',t0:51,out:'t/s4',cam:fr}),S({track:'neon',t0:49.2,out:'t/s5'}),S({track:'neon',t0:5.6,out:'t/s6'}),S({track:'neon',t0:28.5,out:'t/s7'})]));}
