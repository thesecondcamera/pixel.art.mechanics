// Shots: t start; wave: how many karts; sim: [time of the simulation at the start, its speed]; k: camera [t, s, off, up, look s, off, up, lens]
const cl = v => Math.min(1, Math.max(0, v)), sm = v => { v = cl(v); return v * v * (3 - 2 * v); }, mix = (a, b, t) => a + (b - a) * t;
export const END = 29.9;
const RAMP = 1055.2, HIT = 28.35;
const still = (t, {place}) => { const j = t - HIT; if (j <= 0) return {p: place(RAMP, 0, .03), yaw: YAW(place, RAMP), pitch: 0}; const s = RAMP + j * 19 / 2.5, air = Math.max(0, j - (1063 - RAMP) * 2.5 / 19), up = s < 1063 ? 0 : 6.5 * air - 12 * air * air, p = s < 1063 ? place(s, j * 1.2, rise(s)) : place(1062.99, j * 1.2, 0).lerp(place(1072.9, j * 1.2, 0), (s - 1063) / 10); if (s >= 1063) p.y = place(1062, 0, 0).y + .95 + up; return {p, yaw: YAW(place, Math.min(s, 1062)) + j * 1.7, pitch: -air * 2.2, roll: air * 1.9, spin: j * 13}; };
const rise = s => { const k = Math.max(0, s - 1057); return .95 / 6 * k * (6 + k) / 12 + .03; };
const YAW = (place, s) => { const a = place(s, 0), b = place(s + 1, 0); return Math.atan2(-(b.x - a.x), -(b.z - a.z)); };
const push = (t, {place}) => { const j = t - HIT, s = j < 0 ? RAMP - 1.25 + j * 26 / 2.5 : RAMP - 1.25 + 5.6 * (1 - Math.exp(-j * 2.2)) * .9; return s < 1022 ? null : {p: place(s, 0, rise(s)), yaw: YAW(place, s) + (j > 0 ? .5 * (1 - Math.exp(-j * 3)) : 0), spin: s * 1.7}; };
export const SHOTS = [
  {t: 0, wave: 1000, sim: [5.2, 1], k: [[0, 1090, 3, 4.2, 1061, 0, 2.6, 58], [2.6, 1097, 1, 7.5, 1063, 0, 2.6, 60]], dust: .3},
  {t: 2.6, wave: 1, sim: [1.17, 1], hero: 0, k: [[2.6, 1066, -15, 1.5, 0, 0, .5, 46], [4.55, 1075, -11, 3.2, 0, 0, .5, 44]], follow: 1},
  {t: 4.55, wave: 10, sim: [1.3, .82], hero: 0, k: [[4.55, 1083, -5.6, 2.0, 1062, 0, 4.0, 60], [7.65, 1086, -6.2, 2.6, 1066, 0, 1.5, 66]]},
  {t: 7.65, wave: 100, sim: [1.0, 1], hero: 0, k: [[7.65, 1048, 6, 7, 1066, 0, 0, 68], [9.4, 1055, 6, 9.5, 1074, 0, -8, 70]]},
  {t: 9.4, wave: 100, sim: [2.75, .85], hero: 0, k: [[9.4, 1088, -3, 3.6, 1064, 0, 3.6, 62], [10.95, 1091, -3.4, 4.6, 1066, 0, 2.6, 64]]},
  {t: 10.95, wave: 1000, sim: [.72, .86], k: [[10.95, 1062.4, .1, 1.7, 1040, 0, 3.4, 58], [12.95, 1062.4, .1, 1.1, 1050, 0, 1.8, 74]], dust: .6},
  {t: 12.95, wave: 1000, sim: [3.4, 1], k: [[12.95, 1040, 5.4, 4.5, 1066, 0, -1, 74], [15.2, 1049, 5.4, 11, 1069, 0, -5, 74]]},
  {t: 15.2, wave: 1000, sim: [9.5, 1], k: [[15.2, 1066, -3, 26, 1071, 0, -14, 78], [16.6, 1071, -2, 24, 1074, 0, -14, 80]]},
  {t: 16.6, wave: 1000, sim: [15.2, 1.05], k: [[16.6, 1095, 21, 4, 1083, 11, -9, 70], [18.7, 1093, 24, 1, 1083, 13, -14, 72]]},
  {t: 18.7, wave: 1000, sim: [23, 0], hide: [999], empty: still, k: [[18.7, 1061.6, -5.5, 3.4, 1053, 0, 2.2, 60], [19.3, 1061.4, -5.3, 3.3, 1053, 0, 2.2, 60], [19.5, 1058.6, -3.0, 2.3, 1054.6, 0, 1.5, 56], [21.1, 1058.0, -2.5, 2.0, 1054.7, 0, 1.4, 53]], slow: 1},
  {t: 21.1, wave: 1000, sim: [23, 0], hide: [999], empty: still, k: [[21.1, 1050.5, 5.5, 3.0, 1057, 0, .8, 60], [22.9, 1052.3, 3.2, 2.7, 1056, 0, .9, 52]], slow: 1},
  {t: 22.9, wave: 1000, sim: [23, 0], hide: [999], empty: still, k: [[22.9, 1056.9, -1.9, 2.5, 1055.1, 0, .85, 52], [24.25, 1056.5, -1.1, 2.3, 1055.2, 0, .85, 46]], slow: 1},
  {t: 24.25, wave: 1000, sim: [23, 0], hide: [999], empty: still, k: [[24.25, 1057.9, 2.6, 1.5, 1055.2, 0, 1.7, 56], [27.05, 1057.5, 1.5, 1.35, 1055.2, 0, 1.75, 52]], slow: 1},
  {t: 27.05, wave: 1000, sim: [23, 0], hide: [999], empty: still, push, fall: 1, k: [[27.05, 1059.6, -5.6, 2.3, 1053.5, 0, 1.6, 62], [28.3, 1060.6, -6.0, 2.5, 1054.5, 0, 1.4, 60], [END, 1062.3, -6.6, 4.2, 1067, 0, -1.5, 68]]},
];
SHOTS.forEach(s => { s.time = t => s.sim[0] + (t - s.t) * s.sim[1]; });
export const shotAt = t => { let i = 0; while (i < SHOTS.length - 1 && t >= SHOTS[i + 1].t - 1e-4) i++; return i; };
let P = null, Q = null;
export const view = (s, t, {place, get, V}) => { const K = s.k; let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++; const a = K[i], b = K[i + 1], r = (t - a[0]) / (b[0] - a[0]), u = K.length > 2 || s.slow ? sm(r) : r, m = a.map((v, j) => mix(v, b[j], u)); P ??= V(); Q ??= {set() { return this; }, slerp() { return this; }};
  const p = place(m[1], m[2], m[3]), l = s.follow && get(0, undefined, P, Q) ? P.clone().add(V(0, m[6], 0)) : s.fall && t > HIT ? place(m[4], m[5], m[6]).lerp(still(t, {place}).p, sm((t - HIT) / .5)) : place(m[4], m[5], m[6]), j = s.slow ? .012 : .035; p.x += Math.sin(t * 9.1) * j + Math.sin(t * 23) * j * .5; p.y += Math.sin(t * 11.3) * j + Math.sin(t * 29) * j * .5; l.x += Math.sin(t * 7.7) * j * 2; l.y += Math.sin(t * 8.9) * j * 2; return {p, l, fov: m[7] + 7 * Math.exp(-(t - s.t) * 9) * (s.t > 0 && !s.slow ? 1 : 0), blur: s.slow ? 0 : s.t ? .35 + .6 * Math.exp(-(t - s.t) * 9) : .3}; };
