// Version 2: ten shots, the kart always at racing speed. Times follow clock.json (the voice).
const cl = v => Math.min(1, Math.max(0, v)), sm = v => { v = cl(v); return v * v * (3 - 2 * v); }, mix = (a, b, t) => a + (b - a) * t;
export const END = 30.3, PI = Math.PI;
const keys = (K, t) => { if (K.length === 1) return K[0].slice(); let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++; const a = K[Math.max(0, i - 1)], b = K[i], c = K[i + 1], d = K[Math.min(K.length - 1, i + 2)], u = cl((t - b[0]) / (c[0] - b[0])), h = c[0] - b[0]; return b.map((_, k) => { if (!k) return t; const m0 = i ? (c[k] - a[k]) / (c[0] - a[0]) * h : 0, m1 = c === d ? 0 : (d[k] - b[k]) / (d[0] - b[0]) * h, u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * b[k] + (u3 - 2 * u2 + u) * m0 + (3 * u2 - 2 * u3) * c[k] + (u3 - u2) * m1; }); };
// rivals: [name, gap in track steps, side] as functions of the time
const R = (...L) => t => L.map(([k, g, o]) => [k, typeof g === 'function' ? g(t) : g, typeof o === 'function' ? o(t) : o]);
const go = (a, b, t0, t1) => t => mix(a, b, sm((t - t0) / (t1 - t0)));
// chase: [t, yaw, d, h, ly, lz, fov, along]   track: fixed point {s, off, h}, [t, ly, zoom metres]
export const SHOTS = [
  {t: 0, s: 487, v: 10.5, k: [[0, .02, 3.7, .75, 1.15, 1.2, 76, 0], [.8, .16, 4.6, 1.2, 1.3, 2.6, 74, 0], [2.08, -.10, 5.0, 1.25, 1.35, 3.0, 80, 0]], riv: R(['r1', go(1.0, -.9, .3, 1.7), 2.9], ['r2', 5.2, -2.4], ['r3', 8, 2]), boost: [1.1, 2.1], spark: 1, bump: 1.05},
  {t: 2.08, s: 449, v: 10.5, k: [[2.08, -.15, 3.3, .55, 1.0, 1.0, 78, 0], [3.0, -.25, 4.9, 1.2, 1.3, 2.4, 70, 0], [4.08, .10, 5.6, 1.75, 1.4, 2.6, 68, 0], [5.5, .32, 6.0, 2.0, 1.4, 2.4, 68, 0]], riv: R(['r1', go(3.2, 4.4, 2, 5), -2.6], ['r2', 7.5, 2.5]), spark: 1},
  {t: 5.5, s: 441, v: 10, k: [[5.5, -.35, 5.2, 1.5, 1.4, 2.4, 70, 0], [8.08, .30, 6.0, 2.1, 1.5, 2.6, 68, 0]], riv: R(['r1', go(4.6, 3.0, 5.5, 8), 2.8], ['r2', 7.8, -2.5])},
  {t: 8.08, s: 474, v: 10, k: [[8.08, .75, 20, 27, 0, 7, 62, 0], [8.9, .45, 13, 15, .4, 5, 62, 0], [9.8, .12, 5.4, 2.6, 1.0, 2.4, 68, 0], [10.67, -.15, 4.0, .9, 1.1, 1.6, 74, 0]], riv: R(['r1', go(3.4, 2.6, 8, 10.6), -2.7])},
  {t: 10.67, s: 482, v: 10.5, cam: {s: 498.5, off: 1.0, h: .55}, k: [[10.67, .9, 5.0], [13.48, .8, 5.0]], riv: R(['r1', go(-3.4, -2.6, 10.7, 13), 2.2]), slow: [12.0, 12.75, .42]},
  {t: 13.477, s: 446, v: 10, k: [[13.477, PI - .45, 4.6, .55, 1.5, 0, 74, 0], [15.2, PI - .10, 5.6, .9, 2.2, 0, 78, 0], [17.4, PI + .42, 6.6, 1.5, 2.3, 0, 80, 0]], riv: R(['r1', go(-2.6, -.5, 13.5, 17), 2.9]), spark: 1},
  {t: 17.402, s: 470, v: 10, k: [[17.402, -1.75, 5.4, .40, .75, 0, 72, 2.4], [18.6, -1.55, 4.6, .34, .8, 0, 72, .3], [19.8, -1.35, 4.2, .36, .85, 0, 68, -.6], [20.793, -.95, 4.6, .55, 1.0, .6, 72, -.4]], riv: R(['r1', go(.6, 2.0, 17.5, 20.7), 3.0])},
  {t: 20.793, s: 444, v: 11, k: [[20.793, .0, 1.75, 1.95, 1.35, 6, 84, 0], [21.9, .05, 1.9, 1.95, 1.3, 6, 88, 0], [23.036, .0, 2.7, 1.9, 1.3, 5, 84, 0]], riv: R(['r1', go(3.4, 2.1, 20.8, 23), go(-2.4, .9, 20.8, 23)]), spark: 1},
  {t: 23.036, s: 491, v: 9.5, cam: {s: 509, off: -4.6, h: 1.0}, k: [[23.036, 1.3, 6.5], [25.6, 1.7, 7.5]], riv: R(['r1', 2.2, 2.4], ['r2', 4.2, -2.2], ['r3', -2.0, 2.4], ['r4', -3.9, -1.6], ['r5', 6.4, -.6]), spark: 1},
  {t: 25.6, s: 438, v: 10.4255, k: [[25.6, -.30, 4.2, 1.0, 1.2, 2.4, 76, 0], [27.2, .30, 5.2, 1.7, 1.4, 3.0, 72, 0], [28.6, -.28, 4.8, 1.3, 1.3, 3.0, 78, 0], [29.6, -.12, 4.2, .95, 1.2, 2.0, 78, 0], [END, .02, 3.7, .75, 1.15, 1.2, 76, 0]], riv: t => [['r4', mix(1.8, -5, sm((t - 25.7) / 1.8)), -2.8], ['r5', mix(4.2, -5.5, sm((t - 26.3) / 2.6)), 2.9], ['r1', mix(6.5, 1.0, sm((t - 26) / 3.9)), 2.9], ['r2', mix(8.8, 5.2, sm((t - 26) / 4)), -2.4], ['r3', mix(11, 8, sm((t - 26) / 4)), 2]], boost: [27.0, 29.2], spark: 1, bump: 26.7},
];
// a look rolls out from the kart: [from, to, start, seconds, colour]
export const WAVES = [['full', 'box', 4.10, .42, '#b06cff'], ['box', 'wire', 8.20, .75, '#18dce4'], ['wire', 'clay', 9.36, .7, '#ffffff'], ['clay', 'norm', 10.98, .55, '#ff4fb0'], ['norm', 'mat', 11.87, .75, '#ffd93b'], ['mat', 'dark', 14.36, .45, '#0a1c30'], ['dark', 'light', 15.38, .85, '#2ec8ff'], ['light', 'ref', 17.74, .85, '#18dce4'], ['ref', 'rain', 21.2, .7, '#a9d8ff'], ['rain', 'life', 23.48, .8, '#ff4fb0']];
const sum = (f, a, b) => { let s = 0; const n = Math.max(1, Math.ceil(Math.abs(b - a) * 60)), h = (b - a) / n; for (let i = 0; i < n; i++) s += f(a + (i + .5) * h) * h; return s; };
export const shotAt = t => { let i = 0; while (i < SHOTS.length - 1 && t >= SHOTS[i + 1].t - 1e-4) i++; return i; };
const rateOf = q => t => q.slow ? mix(1, q.slow[2], sm((t - q.slow[0] + .15) / .3) * (1 - sm((t - q.slow[1]) / .3))) : 1;
export function timeline(t, only) {
  const n = only ?? shotAt(t), q = SHOTS[n], r = rateOf(q), w = sum(r, q.t, t), k = keys(q.k, t), T = n === SHOTS.length - 1 ? 40 - (END - t) : 40 + n * 6 + w;
  let a = 'full', b = null, wave = null, tone = null; for (const [f, to, t0, d, c] of WAVES) if (t >= t0) { a = to; if (t < t0 + d) { a = f; b = to; wave = 1.2 * Math.pow(460, Math.pow((t - t0) / d, 1.25)); tone = c; } } if (t >= 25.2) a = 'full';
  // "same AI, same corner": the border sweeps over the moving kart
  let split = null; if (t >= 5.5 && t < 7.0) { const u = t - 5.5; split = u < .5 ? mix(1.25, .42, sm(u / .5)) : u < 1.05 ? mix(.42, .62, sm((u - .5) / .55)) : mix(.62, 1.25, sm((u - 1.05) / .42)); }
  const bo = q.boost ? sm((t - q.boost[0]) / .15) * (1 - sm((t - q.boost[1]) / .4)) : 0, hit = q.bump ? Math.exp(-Math.max(0, t - q.bump) * 7) * (t >= q.bump) : 0, cut = Math.exp(-(t - q.t) * 9) * (n > 0), flash = [21.76, 21.92, 22.7].reduce((m, x) => Math.max(m, t >= x ? Math.exp(-(t - x) * 11) : 0), 0);
  return {t, n, s: q.s + q.v * w, T, rate: r(t), riv: q.riv(t), split, wave, a, b, tone, boost: bo, hit, bump: q.bump, flash, spark: q.spark ? 1 : 0, blur: q.cam ? .35 : .8 * r(t) + .5 * cut + .3 * bo, shake: (.012 + .02 * bo + .11 * hit) * r(t),
    cam: q.cam ? {fix: q.cam, ly: k[1], zoom: k[2]} : {yaw: k[1], d: k[2], h: k[3], ly: k[4], lz: k[5], fov: k[6] + 12 * cut + 5 * bo, along: k[7]}};
}
