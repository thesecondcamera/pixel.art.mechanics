// "Comment KART, and I'll throw you off this airship": karts pour over the edge; then the empty one is pushed. t, sim: [time of the simulation, its speed], k: camera [t, s, off, up, look s, off, up, lens]
const cl = v => Math.min(1, Math.max(0, v)), sm = v => { v = cl(v); return v * v * (3 - 2 * v); }, mix = (a, b, t) => a + (b - a) * t;
const YAW = (place, s) => { const a = place(s, 0), b = place(s + 1, 0); return Math.atan2(-(b.x - a.x), -(b.z - a.z)); };
export const shotAt = t => { let i = 0; while (i < SHOTS.length - 1 && t >= SHOTS[i + 1].t - 1e-4) i++; return i; };
export const END = 7.0, HIT = 5.45;
const RAMP = 1055.2, rise = s => { const k = Math.max(0, s - 1057); return .95 / 6 * k * (6 + k) / 12 + .03; };
const still = (t, {place}) => { const j = t - HIT; if (j <= 0) return {p: place(RAMP, 0, .03), yaw: YAW(place, RAMP), pitch: 0}; const s = RAMP + j * 19 / 2.5, air = Math.max(0, j - (1063 - RAMP) * 2.5 / 19), up = s < 1063 ? 0 : 6.5 * air - 12 * air * air, p = s < 1063 ? place(s, j * 1.2, rise(s)) : place(1062.99, j * 1.2, 0).lerp(place(1072.9, j * 1.2, 0), (s - 1063) / 10); if (s >= 1063) p.y = place(1062, 0, 0).y + .95 + up; return {p, yaw: YAW(place, Math.min(s, 1062)) + j * 1.7, pitch: -air * 2.2, roll: air * 1.9, spin: j * 13}; };
const push = (t, {place}) => { const j = t - HIT, s = j < 0 ? RAMP - 1.25 + j * 26 / 2.5 : RAMP - 1.25 + 5.6 * (1 - Math.exp(-j * 2.2)) * .9; return s < 1022 ? null : {p: place(s, 0, rise(s)), yaw: YAW(place, s) + (j > 0 ? .5 * (1 - Math.exp(-j * 3)) : 0), spin: s * 1.7}; };
export const SHOTS = [
  {t: 0, wave: 1000, sim: [8, 1], k: [[0, 1072, 4.5, -5, 1063, 0, 1.5, 70], [2.5, 1071, 2.5, -6.5, 1063, 0, 1, 74]], dust: .3},
  {t: 2.5, wave: 1000, sim: [9.6, .9], k: [[2.5, 1078.6, 8.6, 4.6, 1069, 1.5, -2.6, 66], [4.45, 1079.4, 7.6, 5.0, 1069.5, 1.5, -2.8, 72]]},
  {t: 4.45, wave: 1000, sim: [23, 0], hide: [999], empty: still, push, bang: HIT, blur: 0, look: t => sm((t - HIT) / .5) * .9, k: [[4.45, 1057.6, -2.5, 1.9, 1054.9, 0, 1.5, 56], [5.3, 1058.1, -3.0, 2.0, 1054.7, 0, 1.4, 58], [END, 1062.3, -6.6, 4.2, 1067, 0, -1.5, 68]]},
];
SHOTS.forEach(s => { s.time = t => s.sim[0] + (t - s.t) * s.sim[1]; });
export const view = (s, t, api) => { const {place, V, get} = api, K = s.k; let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++; const a = K[i], b = K[i + 1], u = sm((t - a[0]) / (b[0] - a[0])), m = a.map((v, j) => mix(v, b[j], u)), j = .03 + (s.bang && t > s.bang ? .5 * Math.exp(-(t - s.bang) * 7) : 0); let p, l;
  if (s.chase) { const A = V(); get(s.chase.j, undefined, A, {set() { return this; }, slerp() { return this; }}); p = A.clone().add(V(m[1], m[2], m[3])); l = A.add(V(0, m[6], 0)); } else { p = place(m[1], m[2], m[3]); l = place(m[4], m[5], m[6]); if (s.look) l.lerp(s.empty(t, api).p, s.look(t)); }
  p.x += Math.sin(t * 9.1) * j + Math.sin(t * 43) * j * .5; p.y += Math.sin(t * 11.3) * j + Math.sin(t * 59) * j * .5; l.y += Math.sin(t * 8.9) * j; return {p, l, fov: m[7] + 7 * Math.exp(-(t - s.t) * 9) * (s.t > 0), blur: (s.blur ?? .2) + .5 * Math.exp(-(t - s.t) * 9) * (s.t > 0)}; };
