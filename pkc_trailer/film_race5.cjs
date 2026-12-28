// Records the real website for "Race 5: entries open", one frame at a time on a clock stepped by hand: the garage and the door of the game.
//   node pkc_trailer/film_race5.cjs <preview.html of the website> <out dir> <garage|pit> [test]
// The website is its own one-file build with four invented drivers (preview_snapshot.json). Nothing is sent to the live site.
const {chromium} = require(process.env.PLAYWRIGHT || 'playwright'), fs = require('fs'), path = require('path');
const [,, html, out, what, test] = process.argv, W = 360, H = 514, fps = 60, dt = 1000 / fps;
(async () => {
  fs.mkdirSync(out, {recursive: true}); const pos = {};
  const b = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
  const p = await (await b.newContext({viewport: {width: W, height: H}, deviceScaleFactor: 3, isMobile: true, hasTouch: true})).newPage(); p.on('pageerror', e => console.log('page error:', e.message));
  await p.addInitScript(() => { let now = 1000, q = [], id = 0; performance.now = () => now; window.requestAnimationFrame = f => (q.push([++id, f]), id); window.cancelAnimationFrame = i => { q = q.filter(x => x[0] !== i); }; window.__step = ms => { now += ms; const r = q; q = []; for (const [, f] of r) f(now); }; });
  await p.goto('file://' + path.resolve(html)); await p.waitForFunction(() => window.pam && window.pam.ready, null, {timeout: 60000});
  await p.addStyleTag({content: '.preview,#demo,#demo-cut{display:none!important}*{transition:none!important;caret-color:transparent;scroll-behavior:auto!important}'});
  const step = () => p.evaluate(d => __step(d), dt), at = async (n, s) => { pos[n] = await p.evaluate(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width, r.height]; }, s); };
  const rec = async (tag, d, acts, each) => { acts = acts.slice(); const N = Math.round(d * fps); for (let i = 0; i < N; i++) { const t = i / fps; while (acts.length && t >= acts[0][0] - 1e-6) await acts.shift()[1](t); if (each) await each(t); await step(); if (!test || !(i % +test) || i === N - 1) await p.screenshot({path: `${out}/${tag}_${String(i).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 93}); } console.log(tag, N); };
  const type = (sel, txt, t0, d) => [...txt].map((c, i) => [t0 + d * i, () => p.evaluate(([s, v]) => { document.querySelector(s).value = v; }, [sel, txt.slice(0, i + 1)])]);
  const s = x => { x = Math.min(Math.max(x, 0), 1); return x * x * (3 - 2 * x); };
  if (what === 'garage') {
    await p.evaluate(() => { location.hash = 'garage'; }); await p.waitForTimeout(1200); for (let i = 0; i < 20; i++) await step();
    const pane = "(() => { const e = document.querySelector('#login'); return e.scrollHeight > e.clientHeight + 4 ? e : document.scrollingElement; })()"; const D = await p.evaluate(x => { const q = eval(x), r = document.querySelector('#user').getBoundingClientRect(); const v = Math.max(0, r.top - 215); q.scrollTop = v; return q.scrollTop; }, pane);
    await at('user', '#user'); await at('pin', '#pin'); await at('get', '#login .btn'); await p.evaluate(x => { eval(x).scrollTop = 0; }, pane);
    await rec('login', 1.7, [[.30, () => p.evaluate(() => document.querySelector('#user').focus({preventScroll: true}))], ...type('#user', 'your-name', .32, .045), [.80, () => p.evaluate(() => document.querySelector('#pin').focus({preventScroll: true}))], ...type('#pin', '481516', .84, .055)], t => p.evaluate(([x, v]) => { eval(x).scrollTop = v; }, [pane, D * s(t / .22)]));
    await p.evaluate(() => document.querySelector('#login .btn').click()); await p.waitForTimeout(700); await p.evaluate(() => { document.scrollingElement.scrollTop = 0; });
    // every tap is a tap on the page's own buttons
    const opt = k => () => p.evaluate(k => document.querySelector(`.opts [data-k="${k}"]`).click(), k), tab = k => () => p.evaluate(k => document.querySelector(`.tabs [data-k="t${k}"]`).click(), k);
    await p.evaluate(() => { const g = pam.garage; g.a = g.ta = Math.PI - .9; g.r = g.tr = 3.3; });
    const T = [[.30, opt('base#2FE0F0')], [.62, opt('base#8B3CFF')], [.94, tab('Shapes')], [1.06, opt('shapecheckerX')], [1.06, opt('shapehexagons')], [1.38, opt('shapeColor#FFD93B')], [1.70, opt('shapetriangles')], [2.0, tab('Paint')], [2.08, opt('base#FF5FB2')], [2.34, tab('Lines')], [2.42, opt('linechevron')], [2.42, opt('lineColor#1A1A22')], [2.42, async () => { await tab('Shapes')(); await opt('shapenone')(); await tab('Helmet')(); await opt('helmet#F4F4F0')(); await opt('helmetColor#1A1A22')(); await tab('Lines')(); }], [2.95, async () => { await tab('Lights')(); await opt('glow#10F0F0')(); }]].filter(x => !String(x[1]).includes('checkerX'));
    T.splice(3, 1); console.log(await p.evaluate(() => [...document.querySelectorAll('.opts [data-k]')].map(b => b.dataset.k).join(' ')));
    for (const [n, q] of [['save', '#save'], ['opts', '.opts'], ['tabs', '.tabs']]) await at(n, q);
    await rec('paint', 4.0, T, t => p.evaluate(t => { const g = pam.garage; g.idle = 0; g.ta = Math.PI - .9 + 2.15 * t; g.te = .24 + .12 * Math.sin(1.6 * t); }, t));
  } else {
    await p.evaluate(() => { location.hash = 'play'; }); await p.waitForTimeout(2500); for (let i = 0; i < 3; i++) await step(); const D = 200, scroll = v => p.evaluate(v => { const q = document.querySelector('#pit'); (q.scrollHeight > q.clientHeight + 4 ? q : document.scrollingElement).scrollTop = v; }, v);
    await scroll(D); await at('puser', '#p-user'); await at('start', '#enter [type=submit]'); await scroll(0);
    await rec('pit', 1.8, [[.42, () => p.evaluate(() => document.querySelector('#p-user').focus({preventScroll: true}))], ...type('#p-user', 'your-name', .46, .05)], t => scroll(D * s(t / .30)));
  }
  fs.writeFileSync(`${out}/pos_${what}.json`, JSON.stringify(pos)); console.log(JSON.stringify(pos)); await b.close();
})();
