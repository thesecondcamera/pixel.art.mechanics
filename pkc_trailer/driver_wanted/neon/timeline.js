// "Comment KART: this one has no driver". A kart drives itself through Neon City, badly.
const cl = v => Math.min(1, Math.max(0, v)), sm = v => { v = cl(v); return v * v * (3 - 2 * v); }, mix = (a, b, t) => a + (b - a) * t;
export const PI = Math.PI;
const along = (K, s) => { let i = 0; while (i < K.length - 2 && s > K[i + 1][0]) i++; const [a, x] = K[i], [b, y] = K[i + 1]; return mix(x, y, sm((s - a) / (b - a))); };
const gap = (a, b, t0, t1) => t => mix(a, b, sm((t - t0) / (t1 - t0)));
// t, s start, v, mine: where the empty kart is on the road, riv: [who, gap(t), side], spin, hit (moment of a bang), k: camera keys [t, yaw, distance, height, look up, look ahead, lens]
export const END = 7.2, SHOTS = [
  {t: 0, s: 322, v: 10, mine: s => 2.5 * Math.sin((s - 322) * .36), riv: [['r3', gap(-3.2, -2.5, 0, 2), -3.6], ['r1', gap(-4.6, -3.6, 0, 2), 3.4], ['r2', gap(-7, -6, 0, 2), 0]], k: [[0, 2.72, 5.2, 2.5, .75, 0, 58], [2.15, 3.35, 4.6, 2.2, .75, 0, 56]]},
  {t: 2.15, s: 346, v: 10, mine: s => along([[340, 2], [352, -2.2], [360, 1.6], [372, 5]], s), riv: [['r3', gap(3.4, 1.0, 2.15, 3.1), -2.9], ['r1', gap(5.5, 2.6, 2.15, 4), 3.6]], hit: 2.98, spin: t => .55 * Math.exp(-Math.max(0, t - 2.98) * 2.2) * (t > 2.98), k: [[2.15, .28, 6.6, 3.4, .7, 4.5, 70], [3.85, -.25, 6.8, 3.0, .7, 3, 74]]},
  {t: 3.85, s: 372, v: 8.6, mine: s => along([[372, 4.4], [382, 1], [392, -2]], s), riv: [['r1', gap(2.4, 6, 3.85, 5.3), 4.6], ['r3', gap(-3, 1.4, 3.85, 5.3), -5], ['r2', gap(-7, -2.6, 3.85, 5.3), 4.8]], hit: 3.95, spin: t => PI * 4 * sm((t - 3.9) / 1.45), k: [[3.85, .5, 8.4, 4.4, .4, 2, 70], [5.35, -.1, 7.4, 3.5, .4, 2, 70]]},
  {t: 5.35, s: 318, v: 10, mine: s => 1.5 * Math.sin((s - 336.5) * .36 - .2) , riv: [['r3', gap(-3.8, -3.2, 5.35, 7.2), -3.6], ['r1', gap(-5.4, -4.6, 5.35, 7.2), 3.4], ['r2', gap(-7.4, -7, 5.35, 7.2), 0]], k: [[5.35, 2.5, 3.9, 2.3, .95, 0, 52], [6.5, 2.66, 4.2, 2.3, .95, 0, 53], [7.2, 2.72, 5.0, 2.45, .75, 0, 58]]},
];
export const shotAt = t => { let i = 0; while (i < SHOTS.length - 1 && t >= SHOTS[i + 1].t - 1e-4) i++; return i; };
export const wayOf = () => 0, rivalAt = () => 0;
const keys = (K, t) => { let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++; const a = K[i], b = K[i + 1], u = sm((t - a[0]) / (b[0] - a[0])); return a.map((v, j) => mix(v, b[j], u)); };
export function timeline(t, only) {
  const n = only ?? shotAt(t), q = SHOTS[n], k = keys(q.k, t), cut = Math.exp(-(t - q.t) * 9) * (n > 0), hit = q.hit && t >= q.hit ? Math.exp(-(t - q.hit) * 6) : 0;
  return {t, n, s: q.s + q.v * (t - q.t), T: 40 + t, rate: 1, mine: q.mine, riv: q.riv.map(([a, g, o]) => [a, g(t), o]), spin: q.spin ? q.spin(t) : 0, steer: 1.0 * Math.sin(t * 7.3) + .5 * Math.sin(t * 12.1), lit: null, pulse: 0, split: null, wave: null, a: 'full', b: null, tone: null, boost: 0, hit, bump: q.hit, flash: 0, spark: q.hit && t > q.hit ? 1 : 0, blur: .7 + .5 * cut, shake: .012 + .12 * hit,
    cam: {yaw: k[1], d: k[2], h: k[3], ly: k[4], lz: k[5], fov: k[6] + 9 * cut, along: 0, side: 0}};
}
