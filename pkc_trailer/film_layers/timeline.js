// Where everything is at second t. Times follow clock.json (the voice).
const cl = v => Math.min(1, Math.max(0, v)), sm = v => { v = cl(v); return v * v * (3 - 2 * v); }, mix = (a, b, t) => a + (b - a) * t;
export const END = 30.3, CUT = 4.08; // the lazy prompt appears
const keys = (K, t) => { let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++; const a = K[Math.max(0, i - 1)], b = K[i], c = K[i + 1], d = K[Math.min(K.length - 1, i + 2)], u = cl((t - b[0]) / (c[0] - b[0])), h = c[0] - b[0]; return b.map((_, k) => { if (!k) return t; const m0 = i ? (c[k] - a[k]) / (c[0] - a[0]) * h : 0, m1 = c === d ? 0 : (d[k] - b[k]) / (d[0] - b[0]) * h, u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * b[k] + (u3 - 2 * u2 + u) * m0 + (3 * u2 - 2 * u3) * c[k] + (u3 - u2) * m1; }); };
const PI = Math.PI;
//            t     yaw    d    h    ly   lz  fov
const A = [[0, .42, 5.7, 1.9, 1.7, .3, 60], [2, .12, 5.7, 1.7, 1.6, 2.6, 62], [CUT, -.30, 6.0, 1.9, 1.6, 2.4, 62]];
const B = [[CUT, .34, 5.9, 2.1, 1.5, 2.2, 60], [7.9, .22, 6.2, 2.2, 1.5, 2.0, 60], [10.2, .95, 5.6, 1.8, 1.45, .6, 60], [12.2, 1.95, 4.3, 1.25, 1.25, 0, 58], [14.3, 2.55, 5.2, 1.35, 1.6, 0, 62], [16.6, 3.25, 6.6, 1.6, 2.1, 0, 66], [18.4, 3.75, 5.6, .62, 1.25, 0, 64], [20.4, 4.45, 5.2, .52, 1.15, 0, 62], [22.2, 4.75, 5.4, 1.1, 1.4, 0, 60], [23.5, 4.98, 6.0, 2.3, 1.7, 0, 56], [24.6, 5.35, 6.4, 2.6, 1.6, 0, 60], [25.6, 2 * PI + .10, 7.0, 2.6, 1.7, 2.4, 66], [27.6, 2 * PI - .25, 6.2, 1.8, 1.7, 2.6, 66], [END, 2 * PI + .42, 5.7, 1.9, 1.7, .3, 60]];
// a layer rolls out from the kart: [from, to, start, seconds, colour]
export const WAVES = [['box', 'wire', 8.08, 1.15, '#18dce4'], ['wire', 'clay', 9.36, .95, '#ffffff'], ['clay', 'mat', 10.98, 1.05, '#ffd93b'], ['mat', 'dark', 14.36, .55, '#0a1c30'], ['dark', 'light', 15.2, .95, '#2ec8ff'], ['light', 'ref', 17.74, 1.15, '#18dce4'], ['ref', 'rain', 21.36, .85, '#a9d8ff'], ['rain', 'life', 23.5, 1.3, '#ff4fb0']];
const v = t => t < CUT ? 8 : t < 5.4 ? 6.5 : t < 8 ? mix(6.5, 1.7, sm((t - 5.4) / 2.2)) : t < 24.6 ? 1.7 : mix(1.7, 8.6, sm((t - 24.6) / 1.4));
const rate = t => t < CUT ? 1 : t < 5.4 ? 1 : t < 8 ? mix(1, .42, sm((t - 5.4) / 2.2)) : t < 24.6 ? .42 : mix(.42, 1, sm((t - 24.6) / 1.4));
const sum = (f, a, b) => { let s = 0; const n = Math.max(1, Math.ceil((b - a) * 60)), h = (b - a) / n; for (let i = 0; i < n; i++) s += f(a + (i + .5) * h) * h; return s; };
// near the crowd when it appears; the others come from behind and are ahead at the end, as in the first second
const OFF = t => mix(mix(-.4 + .5 * Math.sin(t * .35), SIDE, sm((t - 20.5) / 2.6)), -.6, sm((t - 24.8) / 2.4)), SIDE = 4.6;
const RIV = t => { if (t < CUT) return [['r1', 5.2 + .12 * t, -3.2, .10], ['r2', 8.2 + .12 * t, 2.6, .16], ['r3', -3.8, 4.6, .12]]; const u = sm((t - 24.8) / 4.6); return [['r1', mix(1.9 + .35 * Math.sin(t), 5.2, u), mix(1.2, -3.2, u), .1], ['r2', mix(4.3, 8.2, u), mix(5.4, 2.6, u), .16], ['r3', mix(-2.6, -3.8, u), mix(.6, 4.6, u), .12]]; };
export function timeline(t) {
  const first = t < CUT, k = keys(first ? A : B, Math.max(first ? 0 : CUT, t)), s = first ? 446 + sum(v, 0, Math.abs(t)) * Math.sign(t) : 462 + sum(v, CUT, t), T = 40 + (t < 0 ? t : sum(rate, 0, t));
  let a = first ? 'full' : 'box', b = null, wave = null, tone = null; for (const [f, to, t0, d, c] of WAVES) { if (t >= t0) { a = to; if (t < t0 + d) { a = f; b = to; const u = (t - t0) / d; wave = 1.2 * Math.pow(460, Math.pow(u, 1.25)); tone = c; } } } if (t >= 25.5 && !first) { a = 'full'; }
  // frame one, and the last seconds: the two games side by side, the border sweeps
  let split = null; if (t < 2.15) split = t < 1.45 ? .50 + .10 * Math.sin(t * 2.3) : mix(.50 + .10 * Math.sin(1.45 * 2.3), -.25, sm((t - 1.45) / .7)); if (t > 27.75) split = t < 28.75 ? mix(-.25, .56, sm((t - 27.75) / .6)) + (t > 28.35 ? .05 * Math.sin((t - 28.35) * 3) : 0) : mix(.56 + .05 * Math.sin(1.2), .50, sm((t - 28.75) / 1.5));
  const fast = first || t > 25.2, dr = first ? 1 : t < 8 ? .55 : 1;
  return {t, s, off: first ? -.6 : OFF(t), riv: RIV(t), yaw: -(.34 + .06 * Math.sin(T * 1.7)) * dr, steer: .30, T, rate: rate(Math.max(0, t)), gap: first ? .12 * t : t < 25 ? .5 : mix(.5, 0, sm((t - 25) / 5)), smoke: fast ? 1 : .3, blur: fast ? .75 : 0, wave, a, b, tone, split, shake: fast ? .008 : 0, cam: {yaw: k[1], d: k[2], h: k[3], ly: k[4], lz: k[5], fov: k[6]}};
}
