// Films the phone scene of "Race 1, part 2" at 3x, one frame at a time: the Instagram page (three stills) and the website.
//   node pkc_trailer/film_site.cjs <preview.html of the website> <file with the name to engrave> <out dir> <fps> [test]
// The site's clock is replaced by one that is stepped by hand, so the film is smooth however slow the machine is.
const {chromium} = require(process.env.PLAYWRIGHT || 'playwright'), fs = require('fs'), path = require('path');
const [,, html, who, out, fps, test] = process.argv, W = 360, H = 528, dt = 1000 / fps;
(async () => {
  fs.mkdirSync(out, {recursive: true}); const pos = {};
  const b = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
  const page = async () => { const p = await (await b.newContext({viewport: {width: W, height: H}, deviceScaleFactor: 3, isMobile: true, hasTouch: true})).newPage(); p.on('pageerror', e => console.log('page error:', e.message)); return p; };
  const at = async (p, name, sel) => { pos[name] = await p.evaluate(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, sel); };
  let p = await page(); await p.goto('file://' + path.join(__dirname, 'instagram_page.html')); await p.waitForTimeout(500);
  const shot = n => p.screenshot({path: `${out}/${n}.png`}), cls = c => p.evaluate(c => { document.body.className = c; }, c);
  await at(p, 'follow', '#follow'); await at(p, 'link', '#link span'); await shot('ig0');
  await p.evaluate(() => { document.querySelector('#n').textContent = '245'; }); await cls('following'); await shot('ig1'); await cls('following sheet'); await at(p, 'row', '#row b'); await shot('ig2');

  p = await page();
  await p.addInitScript(() => { let now = 1000, q = [], id = 0; performance.now = () => now; window.requestAnimationFrame = f => (q.push([++id, f]), id); window.cancelAnimationFrame = i => { q = q.filter(x => x[0] !== i); };
    window.__step = ms => { now += ms; const r = q; q = []; for (const [, f] of r) f(now); }; });
  await p.goto('file://' + path.resolve(html)); await p.waitForTimeout(6000);
  await p.addStyleTag({content: '.preview{display:none!important}*{transition:none!important}'});      // the preview's tools are not on the public site
  const step = () => p.evaluate(d => __step(d), dt);
  const rec = async (tag, sec, before) => { const N = Math.round(sec * fps); for (let i = 0; i < N; i++) { if (before) await before(i / fps); await step(); if (!test || !(i % Math.ceil(N / 3)) || i === N - 1) await p.screenshot({path: `${out}/${tag}_${String(i).padStart(3, '0')}.png`}); } console.log(tag, N); };
  for (let i = 0; i < 40; i++) await step();
  await at(p, 'museum', '.cta .alt'); await rec('home', 1.4);
  await p.evaluate(() => { location.hash = 'museum'; }); await p.waitForTimeout(5000); for (let i = 0; i < 3; i++) await step();
  // a drag across the hall turns the view to the first case; the cursor of the reel follows the same path
  const A = [112, 250], B = [214, 300], D = 1.0; pos.drag = [A, B, D]; await p.mouse.move(...A); await p.mouse.down();
  await rec('hall', 1.7, async t => { const x = Math.min(Math.max((t - 0.15) / D, 0), 1), e = x * x * (3 - 2 * x); await p.mouse.move(A[0] + (B[0] - A[0]) * e, A[1] + (B[1] - A[1]) * e); });
  await p.mouse.up();
  await p.evaluate(w => { const e = document.querySelector('#engrave'); e.value = w; e.dispatchEvent(new Event('input', {bubbles: true})); document.querySelector('.preview').hidden = true; }, fs.readFileSync(who, 'utf8').trim());
  await rec('case', 3.4);
  fs.writeFileSync(out + '/pos.json', JSON.stringify(pos)); await b.close();
})();
