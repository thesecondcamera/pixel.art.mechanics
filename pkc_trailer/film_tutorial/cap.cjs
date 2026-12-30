// node cap.cjs <job.json> : films the real game, frame by frame. job: {track, look, weather, w, h, tag, out, skill, t0, frames|n, fps, cam}
const {chromium}=require('/opt/node22/lib/node_modules/playwright'),fs=require('fs');
const J=JSON.parse(fs.readFileSync(process.argv[2]));const L=Array.isArray(J)?J:[J];
(async()=>{const a=L[0];const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await(await b.newContext({viewport:{width:a.w,height:a.h},deviceScaleFactor:1})).newPage();p.on('pageerror',e=>console.log('ERR',e.message));
await p.addInitScript(t=>{window.PREVIEW_TRACK=t;try{localStorage.setItem('pam.track',JSON.stringify(t).slice(1,-1))}catch(e){}},a.track);
await p.goto('file:///home/user/w/gsite/dist/preview.html');await p.waitForFunction(()=>window.pam&&pam.ready,null,{timeout:90000});
await p.evaluate(()=>{location.hash='play'});await p.waitForFunction(()=>pam.play&&pam.play.world,null,{timeout:90000});
await p.evaluate(async()=>{pam.stop=true;await pam.play.ready});await p.waitForTimeout(300);await p.addScriptTag({path:'/home/user/w/blue.js'});
for(const j of L){fs.mkdirSync(j.out,{recursive:true});const t0=Date.now();
await p.evaluate(j=>{const g=pam.play;g.px.pace&&(g.film.pace=()=>{});g.setLook(j.look||'real');if(g.film)g.film.pace=()=>{};g.weather=null;g.pixel.box=()=>({width:j.w,height:j.h});g.mode='idle';g.setWeather(j.weather||'sun');if(j.look==='pixel'){g.pixel.rows=640;g.pixel.w=0}const NM=['TURBO','BOLT','ROCKET','SPARKY','NITRO','DIESEL','PISTON','CLUTCH','GEARS','DRIFTY','VALVE'],CO=['#E8333A','#2F6BFF','#2FCB5A','#8B3CFF','#FF5FB2','#2FE0F0','#F4F4F0','#FF8A1F','#1A1A22','#FFD93B','#AEB6C2'];g.setRace(j.duel?{level:j.duel,laps:3,lite:ASSETS.lite,who:NM.map((n,i)=>({name:n,look:{...j.kart,star:undefined,base:CO[i],helmet:CO[(i+3)%11],line:['center','none','twin','edges','chevron'][i%5],lineColor:i%2?'#F4F4F0':'#1A1A22'}}))}:null);g.reset();g.y=undefined;g.yaw=null;const KP=j.duel&&PIL(CIRC[j.track]);window.KEY=()=>j.duel?KP(g.s,j.pskill||1.02,j.side||0):(TP.r[tk++]??4);
 const C=CIRC[j.track];if(!window.TP||TP.k!==j.track+j.skill){const r=[];BOT(C)(j.skill||.95,j.drift!==false,undefined,(s,b)=>r.push(b));window.TP={k:j.track+j.skill,r}}
 g.mode='drive';g.show=()=>{};g.sound.engine=()=>{};g.sound.chirp=()=>{};g.sound.bump=()=>{};g.sound.whoosh=()=>{};
 g.hud=()=>{};window.tk=0;if(j.world!==undefined){}const pre=Math.round(j.t0*60);for(let q=0;q<pre;q++){g.keys=KEY();g.tick();if(q>pre-240)g.sync(1/60,1)}
 g.cam.up.set(0,1,0);g.cam.far=1500;window.NOSPEED=!!j.nospeed;if(j.name)g.setKart(j.name,j.kart);window.CAMF=j.cam?new Function('g','u','THREE',j.cam):null;for(let i=0;i<(j.warm||10);i++){g.t+=.05;g.world.update(.05,g.t,g.cam.position,g.kart.position,g.s)}},j);
const n=Math.round(j.d*j.fps),step=60/j.fps;const log=[];
for(let i=0;i<n;i++){if(j.pick&&!j.pick.includes(i)&&false)continue;
 const r=await p.evaluate(([i,step,j])=>{const g=pam.play,sl=j.slow||1;window.ac=(window.ac&&i)?ac:0;ac+=step/sl;while(ac>=.999){ac-=1;if(!g.s.done){g.keys=KEY();g.tick()}}
  const dt=step/60/sl;g.t+=dt;g.sync(dt,Math.min(1,ac+ (sl>1?0:1)));window.DRAW=null;if(CAMF)CAMF(g,i/j.fps,THREE3);if((j.only&&!j.only.includes(i))||i<(j.from||0))return null;if(DRAW)DRAW();else g.draw(dt);const o=g.pixel.canvas;return [o.toDataURL('image/jpeg',.95).split(',')[1],g.s.v,g.s.ms,g.s.boost,o.width,o.height,g.s.i]},[i,step,j]);
 if(r){fs.writeFileSync(`${j.out}/${String(i).padStart(4,'0')}.jpg`,Buffer.from(r[0],'base64'));log.push([i,...r.slice(1)])}}
fs.writeFileSync(j.out+'/log.json',JSON.stringify(log));console.log(j.out,n,((Date.now()-t0)/1000).toFixed(1)+'s',log[0])}
await b.close()})();
