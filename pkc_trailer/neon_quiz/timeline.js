// Version 2: ten shots, the kart always at racing speed. Times follow clock.json (the voice).
const cl = v => Math.min(1, Math.max(0, v)), sm = v => { v = cl(v); return v * v * (3 - 2 * v); }, mix = (a, b, t) => a + (b - a) * t;
export const PI = Math.PI;
const keys = (K, t) => { if (K.length === 1) return K[0].slice(); let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++; const a = K[Math.max(0, i - 1)], b = K[i], c = K[i + 1], d = K[Math.min(K.length - 1, i + 2)], u = cl((t - b[0]) / (c[0] - b[0])), h = c[0] - b[0]; return b.map((_, k) => { if (!k) return t; const m0 = i ? (c[k] - a[k]) / (c[0] - a[0]) * h : 0, m1 = c === d ? 0 : (d[k] - b[k]) / (d[0] - b[0]) * h, u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * b[k] + (u3 - 2 * u2 + u) * m0 + (3 * u2 - 2 * u3) * c[k] + (u3 - u2) * m1; }); };
// "Two bends, one rival: where do you pass?"  Right bend 370-392, left bend 405-430. off: minus = left.
const along = (K, s) => { let i = 0; while (i < K.length - 2 && s > K[i + 1][0]) i++; const [a, x] = K[i], [b, y] = K[i + 1]; return mix(x, y, sm((s - a) / (b - a))); };
export const WAY = {a: [[316, -3.7], [362, -3.9], [380, -4.7], [420, -5.2], [440, -3], [470, -2]], b: [[316, 0], [366, 0], [384, 1.2], [404, -.6], [424, 1], [444, 4.6], [470, 4.2]], c: [[316, 3.7], [360, 3.7], [378, 5.2], [396, 4.6], [424, 5.4], [470, 5]]};
export const wayOf = (k, s) => along(WAY[k], s), rivalAt = s => along([[316, .2], [366, .2], [384, 1.6], [404, .4], [424, -1.4], [444, .4], [470, 0]], s);
const gap = (a, b, t0, t1) => t => mix(a, b, sm((t - t0) / (t1 - t0)));
export const END = 10, SHOTS = [
  {t: 0, s: 343, v: 10, way: 'b', g: gap(4.3, 3.5, 0, 2.7), k: [[0, 0, 5.6, 2.5, .9, 4.5, 72, 0], [1.3, .05, 6.6, 3.6, .7, 7, 72, 0], [2.7, .12, 9.5, 8.5, 0, 14, 68, 0]], spark: 1},
  {t: 2.7, s: 364, v: 10.5, way: 'a', from: 'b', g: gap(2.9, .15, 2.7, 4.3), k: [[2.7, .28, 7.2, 3.6, .8, 5, 72, 0], [3.5, .05, 8.6, 3.5, .8, 4, 74, 0], [4.45, -.10, 8.4, 2.7, .9, 4, 78, 0]], side: .46, spark: 1, boost: [2.9, 4.5]},
  {t: 4.45, s: 378, v: 10, way: 'b', g: gap(2.1, 1.5, 4.5, 6.1), k: [[4.45, .1, 11, 11, 0, 15, 66, 0], [5.3, 0, 7.5, 5, .5, 9, 70, 0], [6.15, -.2, 5.4, 2.1, .9, 5, 74, 0]], spark: 1},
  {t: 6.15, s: 362, v: 10.5, way: 'c', from: 'b', g: gap(2.9, .05, 6.2, 7.8), k: [[6.15, -.28, 7.2, 3.6, .8, 5, 72, 0], [7.1, .05, 7.6, 3.2, .8, 4, 74, 0], [8.1, .16, 7.0, 2.3, .9, 4, 78, 0]], side: .40, spark: 1, boost: [6.3, 7.9], bump: 7.55},
  {t: 8.1, s: 324, v: 10, way: 'b', g: gap(5.4, 4.3, 8.1, 10), k: [[8.1, .15, 12, 13, 0, 16, 64, 0], [9.0, .05, 7.6, 5, .5, 9, 70, 0], [10, 0, 5.6, 2.5, .9, 4.5, 72, 0]], spark: 1},
];
const WAVES = [];
const sum = (f, a, b) => { let s = 0; const n = Math.max(1, Math.ceil(Math.abs(b - a) * 60)), h = (b - a) / n; for (let i = 0; i < n; i++) s += f(a + (i + .5) * h) * h; return s; };
export const shotAt = t => { let i = 0; while (i < SHOTS.length - 1 && t >= SHOTS[i + 1].t - 1e-4) i++; return i; };
const rateOf = () => () => 1;
export function timeline(t, only) {
  const n = only ?? shotAt(t), q = SHOTS[n], r = rateOf(q), w = sum(r, q.t, t), k = keys(q.k, t), T = n === SHOTS.length - 1 ? 40 - (END - t) : 40 + n * 3 + w;
  let a = 'full', b = null, wave = null, tone = null; for (const [f, to, t0, d, c] of WAVES) if (t >= t0) { a = to; if (t < t0 + d) { a = f; b = to; wave = 1.2 * Math.pow(460, Math.pow((t - t0) / d, 1.25)); tone = c; } } if (1) a = 'full';
  // "same AI, same corner": the border sweeps over the moving kart
  let split = null; if (0) { const u = t - 5.5; split = u < .5 ? mix(1.25, .42, sm(u / .5)) : u < 1.05 ? mix(.42, .62, sm((u - .5) / .55)) : mix(.62, 1.25, sm((u - 1.05) / .42)); }
  const bo = q.boost ? sm((t - q.boost[0]) / .15) * (1 - sm((t - q.boost[1]) / .4)) : 0, hit = q.bump ? Math.exp(-Math.max(0, t - q.bump) * 7) * (t >= q.bump) : 0, cut = Math.exp(-(t - q.t) * 9) * (n > 0), flash = [99].reduce((m, x) => Math.max(m, t >= x ? Math.exp(-(t - x) * 11) : 0), 0);
  return {t, n, s: q.s + q.v * w, T, rate: r(t), mine: x => q.from ? mix(wayOf(q.from, x), wayOf(q.way, x), sm((x - q.s - 1.5) / 8)) : wayOf(q.way, x), g: q.g(t), lit: n === 0 || n === 4 ? null : q.way, pulse: t - q.t, split, wave, a, b, tone, boost: bo, hit, bump: q.bump, flash, spark: q.spark ? 1 : 0, blur: q.cam ? .35 : .8 * r(t) + .5 * cut + .3 * bo, shake: (.012 + .02 * bo + .11 * hit) * r(t),
    cam: q.cam ? {fix: q.cam, ly: k[1], zoom: k[2]} : {yaw: k[1], d: k[2], h: k[3], ly: k[4], lz: k[5], fov: k[6] + 12 * cut + 5 * bo, along: k[7], side: (q.side || 0) * sm((t - q.t) / .8)}};
}
