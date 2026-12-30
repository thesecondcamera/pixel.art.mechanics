const fs=require('fs'),{S,Y}=require('./mk.cjs');
const fr=(a,h=.85,d=4.6,da=0,dd=0)=>`const k=g.kart.position,a=g.yaw+Math.PI+(${a})+u*(${da}),D=${d}+u*(${dd});g.cam.position.set(k.x+Math.sin(a)*D,k.y+${h},k.z+Math.cos(a)*D);g.cam.lookAt(k.x,k.y+1.35,k.z);g.cam.fov=64;g.cam.userData.shift=[0,0];`;
const F=(o,tr,t0,d,x={})=>S({track:tr,fps:30,t0,d,out:'f/'+o,...x}),px={look:'pixel'},st={...Y,star:1};
const J={
 a:[F('o_open','olympus',3.2,2.6,{cam:fr(.75,.9,5,-.2)}),F('o_zeus','olympus',13.2,2.2),F('ch4','olympus',47.6,2.4)],
 b:[F('o_jump','olympus',37.6,4.1),F('o_race','olympus',5.2,1.0,{duel:'medium'})],
 c:[F('p_fair','piston',20.6,2.2),F('p_grid','piston',47.2,2.5,{cam:fr(.45,.9,4.8,.06)}),F('p_h','piston',5,1.1)],
 d:[F('n_ch1','neon',9.6,2.5,{duel:'medium',cam:fr(.3,1.2,6,-.1)}),F('n_city','neon',8.4,1.4),F('n_ch3','neon',49.9,2.5,{cam:fr(.5,.9,4.8,-.08)}),F('n_race','neon',5.4,4.3,{duel:'easy',pskill:1.05})],
 e:[F('m_front','monza',3.6,4.7,{...px,duel:'medium',cam:fr(.42,.85,4.8,-.03)}),F('m_rear','monza',8.6,7.9,{...px,duel:'medium'}),F('m_star','monza',11.6,3.2,{...px,kart:st,cam:fr(.45,.85,4.6,-.05)}),F('m_low','monza',30,6.4,{...px}),F('m_end','monza',8.2,3.0,{...px,duel:'easy',side:2,cam:fr(.25,1.4,6.2,-.05)}),F('m_c3','monza',50,3.2,{...px,cam:fr(.55,.85,4.6,-.06)})]};
// garage: every word of the voice changes one thing. times are seconds from 24.5
const L0={...Y,base:'#F4F4F0',line:'none',shape:'none',helmet:'#F4F4F0',helmetDesign:'plain',helmetColor:'#1A1A22',rim:'#AEB6C2',glow:'none'};
const G=[[0,L0],[2.24,{base:'#2F6BFF'}],[2.65,{line:'chevron',lineColor:'#FFD93B'}],[3.0,{line:'twin',lineColor:'#FFD93B'}],[3.53,{shape:'hexagons',shapeColor:'#10F0F0'}],[3.8,{shape:'triangles',shapeColor:'#E8333A',cover:'rear'}],[4.08,{helmet:'#E8333A',helmetDesign:'stripe',helmetColor:'#F4F4F0'}],[4.49,{glow:'#10F0F0',rim:'#FFD93B'}]];
const FIN=Object.assign({},...G.map(x=>x[1]));J.e.find(x=>x.out==='f/m_c3').kart=FIN;
for(const k in J)fs.writeFileSync(`J_${k}.json`,JSON.stringify(J[k]));
const gar=`const G=${JSON.stringify(G)};let l={};for(const [t,o] of G)if(u>=t-.02)Object.assign(l,o);const s=JSON.stringify(l);if(s!==m._s){m._s=s;m.kart.setLook(l);m.px.palette(['#2F6BFF','#E8333A','#FF5FB2','#6a50b4','#FFD93B','#10F0F0','#F4F4F0']);}`;
const nm="m.kart.setName('your name');";
fs.writeFileSync('J_g.json',JSON.stringify([
 {what:'garage',out:'f/g_paint',d:8.4,fps:30,setup:nm,each:gar+"m.ta=Math.PI-.95+u*.30;m.te=.3+.08*Math.sin(u);m.tr=3.45;m.a=m.ta;m.e=m.te;m.r=m.tr;"},
 {what:'garage',out:'f/g_ch2',d:2.3,fps:30,kart:Y,setup:nm+"m.kart.setLook(Y);",each:"m.ta=Math.PI+1.5-u*.55;m.te=.16;m.tr=3.7-u*.2;m.a=m.ta;m.e=m.te;m.r=m.tr;"},
 {what:'garage',out:'f/g_star',d:2.3,fps:30,kart:st,setup:nm+"m.kart.setLook(Y);",each:"m.ta=Math.PI-.45+u*.22;m.te=.5;m.tr=2.75-u*.3;m.a=m.ta;m.e=m.te;m.r=m.tr;"}]));
fs.writeFileSync('J_m.json',JSON.stringify([{what:'museum',out:'f/mus',d:4.2,fps:30,setup:"m.engrave(0,'your name');m.go(-1);m.walk=3.5;for(let i=0;i<30;i++)m.frame(i/10,.1)",each:"if(u<.75){m.focus=-1;m.walk=3.5-u*4}else if(m.focus!==0)m.go(0);"}]));
