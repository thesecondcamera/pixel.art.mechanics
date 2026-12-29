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
await p.evaluate(j=>{const g=pam.play;g.px.pace&&(g.film.pace=()=>{});g.setLook(j.look||'real');if(g.film)g.film.pace=()=>{};g.weather=null;g.pixel.box=()=>({width:j.w,height:j.h});g.mode='idle';g.setWeather(j.weather||'sun');g.reset();g.y=undefined;g.yaw=null;
 const C=CIRC[j.track];if(!window.TP||TP.k!==j.track+j.skill){const r=[];BOT(C)(j.skill||.95,j.drift!==false,undefined,(s,b)=>r.push(b));window.TP={k:j.track+j.skill,r}}
 g.mode='drive';g.show=()=>{};g.sound.engine=()=>{};g.sound.chirp=()=>{};g.sound.bump=()=>{};g.sound.whoosh=()=>{};
 g.hud=()=>{};window.tk=0;if(j.world!==undefined){}const pre=Math.round(j.t0*60);while(tk<pre){g.keys=(TP.r[tk++]??4);g.tick();if(tk>pre-240)g.sync(1/60,1)}
 g.cam.up.set(0,1,0);g.cam.far=1500;window.NOSPEED=!!j.nospeed;if(j.name)g.setKart(j.name,j.kart);window.CAMF=j.cam?new Function('g','u','THREE',j.cam):null;for(let i=0;i<(j.warm||10);i++){g.t+=.05;g.world.update(.05,g.t,g.cam.position,g.kart.position,g.s)}},j);
const n=Math.round(j.d*j.fps),step=60/j.fps;const log=[];
for(let i=0;i<n;i++){if(j.pick&&!j.pick.includes(i)&&false)continue;
 const r=await p.evaluate(([i,step,j])=>{const g=pam.play,sl=j.slow||1;window.ac=(window.ac&&i)?ac:0;ac+=step/sl;while(ac>=.999){ac-=1;if(!g.s.done){g.keys=(TP.r[tk++]??4);g.tick()}}
  const dt=step/60/sl;g.t+=dt;g.sync(dt,Math.min(1,ac+ (sl>1?0:1)));window.DRAW=null;if(CAMF)CAMF(g,i/j.fps,THREE3);if((j.only&&!j.only.includes(i))||i<(j.from||0))return null;if(DRAW)DRAW();else g.draw(dt);const o=g.pixel.canvas;return [o.toDataURL('image/jpeg',.95).split(',')[1],g.s.v,g.s.ms,g.s.boost,o.width,o.height,g.s.i]},[i,step,j]);
 if(r){fs.writeFileSync(`${j.out}/${String(i).padStart(4,'0')}.jpg`,Buffer.from(r[0],'base64'));log.push([i,...r.slice(1)])}}
fs.writeFileSync(j.out+'/log.json',JSON.stringify(log));console.log(j.out,n,((Date.now()-t0)/1000).toFixed(1)+'s',log[0])}
await b.close()})();
