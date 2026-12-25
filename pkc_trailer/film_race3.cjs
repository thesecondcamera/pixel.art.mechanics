// Records the screen of the real website for "Race 3: entries open", one frame at a time on a clock stepped by hand.
//   node pkc_trailer/film_race3.cjs <preview.html of the website> <out dir> <config.json of the reel> <file with the buttons of a lap> <stills|site|lap|corner|finish|champ> [test]
// The website is its own one-file build, with the live grid and one invented driver, "your-name" (id 900). The lap is really
// driven by the game's physics: `buttons` is a tape written by the website's tools/bot.mjs. Nothing is sent to the live site.
const {chromium} = require(process.env.PLAYWRIGHT || 'playwright'), fs = require('fs'), path = require('path');
const [,, html, out, cfgf, tapef, what, test] = process.argv, cfg = JSON.parse(fs.readFileSync(cfgf)), ev = cfg.events, fps = cfg.fps, W = 360, H = 514, dt = 1000 / fps;
(async () => {
  fs.mkdirSync(out, {recursive: true}); const pos = {}, wide = ['lap', 'corner', 'finish'].includes(what);
  const b = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
  const p = await (await b.newContext({viewport: wide ? {width: 844, height: 390} : {width: W, height: H}, deviceScaleFactor: wide ? 1080 / 844 : 3, isMobile: true, hasTouch: true})).newPage(); p.on('pageerror', e => console.log('page error:', e.message));
  const at = async (name, sel) => { pos[name] = await p.evaluate(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width, r.height]; }, sel); };
  const css = t => p.addStyleTag({content: t});
  if (what === 'stills') {
    await p.goto('file://' + path.join(__dirname, 'entry_pages.html')); await p.waitForTimeout(500);
    await p.evaluate(() => { for (const w = document.createTreeWalker(document.body, 4); w.nextNode();) w.currentNode.data = w.currentNode.data.replace('Race 2', 'Race 3').replace('#004', '#035'); });
    const shot = async (n, c, t) => { await p.evaluate(([c, t]) => { document.body.className = c; if (t !== undefined) document.querySelector('#txt').textContent = t; }, [c, t]); await p.screenshot({path: `${out}/${n}.png`}); };
    await shot('c0', 'reel'); await at('follow', '#follow'); await at('field', '#txt'); await shot('c1', 'reel followed');
    for (const [i, t] of ['', 'K', 'KA', 'KAR', 'KART'].entries()) await shot('t' + i, 'reel followed typing', t + '|');
    await at('post', '#post'); await shot('c2', 'reel followed posted'); await shot('c3', 'reel followed replied');
  } else {
    await p.addInitScript(() => { let now = 1000, q = [], id = 0; performance.now = () => now; window.requestAnimationFrame = f => (q.push([++id, f]), id); window.cancelAnimationFrame = i => { q = q.filter(x => x[0] !== i); };
      window.__step = ms => { now += ms; const r = q; q = []; for (const [, f] of r) f(now); }; });
    await p.goto('file://' + path.resolve(html)); await p.waitForFunction(() => window.pam && window.pam.ready, null, {timeout: 120000});
    await css('.preview,#demo,#demo-cut{display:none!important}*{transition:none!important;caret-color:transparent;scroll-behavior:auto!important}');      // the preview's own notes are not on the public site
    const step = () => p.evaluate(d => __step(d), dt), click = s => p.evaluate(s => document.querySelector(s).click(), s), log = [];
    const rec = async (tag, t0, t1, acts, each) => { const N = Math.round((t1 - t0) * fps); acts = acts.slice(); for (let i = 0; i < N; i++) { const t = t0 + i / fps; while (acts.length && t >= acts[0][0] - 1e-6) await acts.shift()[1](t); if (each) await each(t); await step();
      if (wide) log.push(await p.evaluate(() => [pam.play.buttons(), pam.play.s.boost, pam.play.s.drift, pam.play.s.ms]));
      if (!test || !(i % +test) || i === N - 1) await p.screenshot({path: `${out}/${tag}_${String(i).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 94}); } console.log(tag, N); };
    const s = x => { x = Math.min(Math.max(x, 0), 1); return x * x * (3 - 2 * x); };
    const type = (sel, txt, t0, d) => [...txt].map((c, i) => [t0 + d * i, () => p.evaluate(([s, v]) => { document.querySelector(s).value = v; }, [sel, txt.slice(0, i + 1)])]);
    const lap = async () => {                                                             // as a driver would: name, start; then the tape's buttons
      await p.evaluate(tape => { const A = 'abcdefghijklmnopqrstuvwxyzABCDEF'; window.__b = [...tape.matchAll(/([a-zA-F])(\d+)/g)].flatMap(m => Array(+m[2]).fill(A.indexOf(m[1]))); }, fs.readFileSync(tapef, 'utf8').trim());
      await p.evaluate(() => { location.hash = 'play'; }); await p.waitForTimeout(2500); for (let i = 0; i < 3; i++) await step();
      await p.evaluate(() => { document.querySelector('#p-user').value = 'your-name'; document.querySelector('#enter [type=submit]').click(); }); await p.waitForTimeout(1200);
      await p.evaluate(() => { const g = pam.play; if (g.mode === 'turn') g.go(); g.buttons = () => g.mode === 'drive' ? __b[g.s.tick] || 0 : 0; }); await step();
    };
    const ahead = n => p.evaluate(n => { const g = pam.play; g.wait = 0; g.mode = 'drive'; g.root.dataset.mode = 'drive'; g.lamp = 4; document.querySelector('.lights').dataset.n = 5; while (g.s.tick < n) g.tick(); g.yaw = null; g.show(); }, n);
    if (what === 'site') {
      for (let i = 0; i < 40; i++) await step();
      await at('play', 'nav a[href="#play"]'); await rec('home', ev.web, ev.tap_play + 0.10, []);
      await p.evaluate(() => { location.hash = 'play'; }); await p.waitForTimeout(3000); for (let i = 0; i < 3; i++) await step();
      const scroll = v => p.evaluate(v => { const q = document.querySelector('#pit'); (q.scrollHeight > q.clientHeight + 4 ? q : document.scrollingElement).scrollTop = v; }, v), D = 200;      // a thumb brings the field up
      await scroll(D); await at('user', '#p-user'); await at('start', '#enter [type=submit]'); await scroll(0);
      await rec('pit', ev.tap_play + 0.10, ev.turn, [[ev.tap_user, () => p.evaluate(() => document.querySelector('#p-user').focus({preventScroll: true}))], ...type('#p-user', 'your-name', ev.tap_user + 0.10, 0.06)], t => scroll(D * s((t - ev.tap_play - 0.10) / 0.22)));
    } else if (what === 'lap') {
      await lap(); await p.evaluate(w => { pam.play.wait = w; }, ev.go - ev.game); await rec('lap', ev.game, ev.corner, [], () => p.evaluate(() => pam.play.show()));
    } else if (what === 'corner') {
      const n = cfg.tape.boost - Math.round((cfg.tape.boost_at - ev.corner) * fps); await lap(); await ahead(n - 60); for (let i = 0; i < 60; i++) await step();       // a second of run-up settles the camera and the smoke
      console.log('tick wanted', n, 'is', await p.evaluate(() => pam.play.s.tick));
      await rec('corner', ev.corner, ev.finish, [], () => p.evaluate(() => pam.play.show()));
    } else if (what === 'finish') {
      await lap(); const end = await p.evaluate(() => __b.length); await ahead(end - 60 - Math.round((ev.line - ev.finish) * fps)); for (let i = 0; i < 60; i++) await step();
      await rec('finish', ev.finish, ev.tap_best + 0.10, [], () => p.evaluate(() => pam.play.show())); await at('best', '#keep');
      await click('#keep'); await p.setViewportSize({width: W, height: H}); await p.waitForTimeout(800); fs.writeFileSync(`${out}/laps.json`, await p.evaluate(() => localStorage.getItem('pam.laps.v1') || '{}'));
    } else if (what === 'champ') {
      // the board in the pit, with the lap just driven; then from the home page to the championship
      await p.evaluate(v => { localStorage.setItem('pam.laps.v1', v); localStorage.setItem('pam.pilot', '900'); }, fs.readFileSync(`${out}/laps.json`, 'utf8')); await p.reload(); await p.waitForFunction(() => window.pam && window.pam.ready, null, {timeout: 120000});
      await css('.preview,#demo,#demo-cut{display:none!important}*{transition:none!important;caret-color:transparent;scroll-behavior:auto!important}');
      await p.evaluate(() => { location.hash = 'play'; }); await p.waitForTimeout(2500); for (let i = 0; i < 3; i++) await step();
      const y = await p.evaluate(() => { const e = document.querySelector('#b-title'), q = document.querySelector('#pit'); window.__q = q.scrollHeight > q.clientHeight + 4 ? q : document.scrollingElement; return e.getBoundingClientRect().top - q.getBoundingClientRect().top - 14; });
      await rec('board', ev.board, ev.row, [], t => p.evaluate(v => { __q.scrollTop = v; }, y * s((t - ev.board - 0.05) / 0.45)));
      await p.evaluate(() => { location.hash = 'home'; [...document.querySelectorAll('#tower li')].find(l => l.textContent.includes('your-name')).remove(); }); await p.waitForTimeout(800);      // the invented driver is not on the real grid for (let i = 0; i < 20; i++) await step();
      const top = sel => p.evaluate(s => document.querySelector(s).getBoundingClientRect().top + scrollY, sel), link = await top('a[href="#championship"]'), table = await top('#championship h2');
      const a = link - 330; await p.evaluate(v => scrollTo(0, v), a - 260);
      await rec('home2', ev.champ, ev.tap_champ + 0.10, [], t => p.evaluate(v => scrollTo(0, v), a - 260 + 260 * s((t - ev.champ) / 0.85))); await at('champ', 'a[href="#championship"]');
      await rec('champ', ev.tap_champ + 0.10, ev.final, [], t => p.evaluate(v => scrollTo(0, v), table - 84 + 150 * s((t - ev.tap_champ - 0.45) / 0.8)));
    }
    if (wide) fs.writeFileSync(`${out}/log_${what}.json`, JSON.stringify(log));
  }
  fs.writeFileSync(`${out}/pos_${what}.json`, JSON.stringify(pos)); console.log(JSON.stringify(pos)); await b.close();
})();
