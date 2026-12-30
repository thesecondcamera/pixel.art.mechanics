const {chromium}=require('/opt/node22/lib/node_modules/playwright'),fs=require('fs'),{Y}=require('./mk.cjs');
(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await(await b.newContext({viewport:{width:390,height:780},deviceScaleFactor:2,hasTouch:true,isMobile:true})).newPage();p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('file:///home/user/w/gsite/dist/preview.html');await p.waitForFunction(()=>window.pam&&pam.ready,null,{timeout:90000});
await p.addStyleTag({content:'.preview,#demo,#demo-cut,#b-title,#pit>.board,#b-note{display:none!important}*{transition:none!important;scroll-behavior:auto!important}'});
await p.evaluate(()=>{location.hash='play'});await p.waitForFunction(()=>pam.play&&pam.play.world,null,{timeout:90000});await p.waitForTimeout(1500);await p.evaluate(()=>{pam.stop=true});
fs.mkdirSync('f/ph_pit',{recursive:true});const q=[];const shot=async n=>{await p.screenshot({path:`pp${n}.jpg`,type:'jpeg',quality:95})};
console.log(await p.evaluate(()=>{const f=s=>{const e=document.querySelector(s);if(!e)return s;const r=e.getBoundingClientRect();return [s,r.x|0,r.y|0,r.width|0,r.height|0]};return JSON.stringify([f('nav a[href="#play"]'),f('#modes'),f('#tracks'),f('#start'),f('#pit'),document.documentElement.scrollHeight,document.querySelector('#pit').scrollHeight,innerHeight])}));
await shot(0);await p.evaluate(()=>{document.querySelector('#tracks').scrollIntoView({block:'center'})});await p.waitForTimeout(200);await shot(1);
for(const [i,k] of ['neon','olympus','piston'].entries()){await p.evaluate(k=>{const c=[...document.querySelectorAll('#tracks button')];c.forEach(b=>{const on=b.dataset.k===k;b.classList.toggle('on',on);if(b.hasAttribute('aria-pressed'))b.setAttribute('aria-pressed',on)})},k);await shot(2+i)}
await b.close()})();
