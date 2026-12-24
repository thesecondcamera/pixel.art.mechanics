// Films the phone scenes of "Race 2: entries open" at 3x: the comment and the message with the PIN (stills), the website's
// garage and museum (one frame at a time, on a clock that is stepped by hand).
//   node pkc_trailer/film_race2.cjs <preview.html of the website, with a driver "your-name"> <out dir> <events.json> <fps> <stills|garage|museum> [test]
const {chromium} = require(process.env.PLAYWRIGHT || 'playwright'), fs = require('fs'), path = require('path');
const [,, html, out, evf, fps, what, test] = process.argv, W = 360, H = 514, dt = 1000 / fps, ev = JSON.parse(fs.readFileSync(evf));
(async () => {
  fs.mkdirSync(out, {recursive: true}); const pos = {};
  const b = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
  const page = async () => { const p = await (await b.newContext({viewport: {width: W, height: H}, deviceScaleFactor: 3, isMobile: true, hasTouch: true})).newPage(); p.on('pageerror', e => console.log('page error:', e.message)); return p; };
  const at = async (p, name, sel) => { pos[name] = await p.evaluate(s => { const r = (typeof s === 'string' ? document.querySelector(s) : 0).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width, r.height]; }, sel); };
  if (what === 'stills') {
    const p = await page(); await p.goto('file://' + path.join(__dirname, 'entry_pages.html')); await p.waitForTimeout(500);
    const shot = async (n, c, txt) => { await p.evaluate(([c, t]) => { document.body.className = c; if (t !== undefined) document.querySelector('#txt').textContent = t; }, [c, txt]); await p.screenshot({path: `${out}/${n}.png`}); };
    await shot('c0', 'reel'); await at(p, 'follow', '#follow'); await at(p, 'field', '#txt'); await shot('c1', 'reel followed');
    for (const [i, t] of ['', 'K', 'KA', 'KAR', 'KART'].entries()) await shot('t' + i, 'reel followed typing', t + '|');
    await at(p, 'post', '#post'); await shot('c2', 'reel followed posted'); await shot('c3', 'reel followed replied'); await shot('d0', 'dm'); await shot('d1', 'dm sent'); await at(p, 'pin', '#pin');
    await p.goto('file://' + path.join(__dirname, 'instagram_page.html')); await p.waitForTimeout(500); await p.evaluate(() => { document.querySelector('#n').textContent = '245'; });
    await shot('ig1', 'following'); await at(p, 'link', '#link span'); await shot('ig2', 'following sheet'); await at(p, 'row', '#row b');
  } else {
    const p = await page();
    await p.addInitScript(() => { let now = 1000, q = [], id = 0; performance.now = () => now; window.requestAnimationFrame = f => (q.push([++id, f]), id); window.cancelAnimationFrame = i => { q = q.filter(x => x[0] !== i); };
      window.__step = ms => { now += ms; const r = q; q = []; for (const [, f] of r) f(now); }; });
    await p.goto('file://' + path.resolve(html)); await p.waitForFunction(() => window.pam && window.pam.ready, null, {timeout: 90000});
    // only layout: the header leaves room for the page, and controls stay above Instagram's own buttons
    await p.addStyleTag({content: '.preview,#demo{display:none!important}*{transition:none!important;caret-color:transparent}.g header{display:none}.g{--head:0px!important}.g #v-garage:not([hidden]){grid-template-rows:var(--bay,176px) auto!important;transform:translateY(calc(var(--up,0)*-1px));overflow:visible}.g .opts{flex:none}.g .views,.g [data-k="glow#E8333A"]~label{display:none}.g #login{padding:12px 18px}.g #login h1{font-size:16px;margin-bottom:6px}.g #login p{margin:0;font-size:15px;line-height:19px}.g #login label{margin-top:8px}.g .panel{overflow:visible}#v-museum .plaque{bottom:150px!important}'});
    const step = () => p.evaluate(d => __step(d), dt); let n = 0;
    const rec = async (tag, t0, t1, acts) => { const N = Math.round((t1 - t0) * fps); acts = acts.slice(); for (let i = 0; i < N; i++) { const t = t0 + i / fps; while (acts.length && t >= acts[0][0] - 1e-6) await acts.shift()[1](t); for (const e of every) await e(t); await step();
      if (!test || !(i % +test) || i === N - 1) await p.screenshot({path: `${out}/${tag}_${String(i).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 94}); } console.log(tag, N); };
    const css = (k, v) => p.evaluate(([k, v]) => document.documentElement.style.setProperty(k, v), [k, v]), s = x => { x = Math.min(Math.max(x, 0), 1); return x * x * (3 - 2 * x); };
    let every = [];
    if (what === 'garage') {
      for (let i = 0; i < 40; i++) await step();
      await at(p, 'garage', '.cta .btn'); await rec('home', ev.tap_row + 0.10, ev.tap_garage + 0.10, []);
      await p.evaluate(() => { document.documentElement.classList.add('g'); document.documentElement.style.setProperty('--bay', '70px'); location.hash = 'garage'; }); await p.waitForTimeout(3000); for (let i = 0; i < 3; i++) await step();
      await p.evaluate(() => { const j = document.querySelector('#join'); j.firstChild.data = 'No kart yet? Entries for Race 2 are open: comment KART under the latest reel on '; j.lastChild.data = '.'; });   // as the site says once the race is open
      await at(p, 'user', '#user'); await at(p, 'pin_f', '#pin'); await at(p, 'get', '#login .btn');
      const type = (sel, txt, t0, d) => [...txt].map((c, i) => [t0 + d * i, () => p.evaluate(([s, v]) => { document.querySelector(s).value = v; }, [sel, txt.slice(0, i + 1)])]);
      const click = sel => p.evaluate(s => document.querySelector(s).click(), sel);
      const focus = sel => p.evaluate(s => document.querySelector(s).focus({preventScroll: true}), sel);
      await rec('login', ev.tap_garage + 0.10, ev.tap_get + 0.05, [[ev.tap_user, () => focus('#user')], ...type('#user', 'your-name', ev.tap_user + 0.08, 0.045), [ev.tap_pin, () => focus('#pin')], ...type('#pin', '480215', ev.tap_pin + 0.08, 0.07)]);
      await css('--bay', '176px'); await click('#login .btn'); await p.waitForTimeout(800); await p.evaluate(() => { window.dispatchEvent(new Event('resize')); }); for (let i = 0; i < 2; i++) await step();
      const look = (key, sel) => at(p, key, sel);
      every = [t => p.evaluate(v => { const g = pam.garage; g.ta += v; g.idle = 0; }, 0.0055 * 60 / fps), t => css('--up', Math.round(64 * s((t - ev.tap_neon - 0.22) / 0.35)))];
      await look('paint', '[data-k="base#FF5FB2"]'); await look('lines', '[data-k="tLines"]');
      await rec('edit', ev.tap_get + 0.05, ev.web_out, [[ev.tap_paint, async () => { await click('[data-k="base#FF5FB2"]'); }], [ev.tap_lines, async () => { await click('[data-k="tLines"]'); await look('chevron', '[data-k="linechevron"]'); }],
        [ev.tap_chevron, async () => { await click('[data-k="linechevron"]'); await click('[data-k="lineColor#1A1A22"]'); await look('lights', '[data-k="tLights"]'); }], [ev.tap_lights, async () => { await click('[data-k="tLights"]'); await look('neon', '[data-k="glow#10F0F0"]'); }],
        [ev.tap_neon, () => click('[data-k="glow#10F0F0"]')], [ev.tap_neon + 0.60, () => look('save', '#save')], [ev.tap_save, () => click('#save')]]);
    } else {
      await p.evaluate(() => { location.hash = 'museum'; }); await p.waitForTimeout(4000); await p.evaluate(() => { pam.museum.yaw = 0.0; pam.museum.walk = 2.2; }); for (let i = 0; i < 60; i++) await step();
      every = [t => t < ev.tap_case && p.evaluate(v => { pam.museum.yaw = v; }, -0.42 * s((t - ev.museum - 0.10) / 0.80)), t => t < ev.tap_case && t > ev.tap_case - 0.03 && p.evaluate(() => { const m = pam.museum, v = m.slots[1].g.position.clone(); v.y = 1.5; v.project(m.cam); const r = m.px.canvas.getBoundingClientRect(); window.__c = [r.x + (v.x + 1) / 2 * r.width, r.y + (1 - v.y) / 2 * r.height]; })];
      await rec('museum', ev.museum, ev.final, [[ev.tap_case, async () => { pos.case = await p.evaluate(() => window.__c); await p.evaluate(() => pam.museum.go(1)); }]]);
    }
  }
  fs.writeFileSync(`${out}/pos_${what}.json`, JSON.stringify(pos)); console.log(JSON.stringify(pos)); await b.close();
})();
