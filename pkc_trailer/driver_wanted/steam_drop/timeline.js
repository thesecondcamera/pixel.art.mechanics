// "Comment KART, and this happens": a kart falls out of the sky, then the others arrive. t, sim: [time of the simulation, its speed], k: camera [t, s, off, up, look s, off, up, lens]
const cl = v => Math.min(1, Math.max(0, v)), sm = v => { v = cl(v); return v * v * (3 - 2 * v); }, mix = (a, b, t) => a + (b - a) * t;
const YAW = (place, s) => { const a = place(s, 0), b = place(s + 1, 0); return Math.atan2(-(b.x - a.x), -(b.z - a.z)); };
export const shotAt = t => { let i = 0; while (i < SHOTS.length - 1 && t >= SHOTS[i + 1].t - 1e-4) i++; return i; };
export const END = 6.6, LAND = 1.72;
const AT = 1050, turn = .5;
const fall = (t, {place}) => { const u = LAND - t, j = t - LAND, h = u > 0 ? 6.4 * (1 - (t / LAND) ** 2) * .55 + 6.4 * .45 * (u / LAND) : Math.max(0, .9 * Math.sin(Math.min(1, j / .34) * Math.PI)) + (j > .34 ? Math.max(0, .18 * Math.sin(Math.min(1, (j - .34) / .18) * Math.PI)) : 0), p = place(AT, 0, .03); p.y += h; const q = u > 0 ? u / LAND : 0; return {p, yaw: YAW(place, AT) + turn * q * 5, pitch: q * 3.6, roll: q * 1.5 + (j > 0 && j < .6 ? .10 * Math.sin(j * 22) * Math.exp(-j * 6) : 0), spin: t * 6, steer: .3 * Math.sin(t * 5)}; };
const puffs = (t, {place, V, hsh}) => { const j = t - LAND, o = []; if (j < 0 || j > 1.5) return o; for (let i = 0; i < 54; i++) { const a = i / 54 * 6.283 + hsh(i, 1), v = 3 + hsh(i, 2) * 5, d = v * (1 - Math.exp(-j * 3)) / 2.2 + 1.3, p = place(AT, 0, .25 + j * (.5 + hsh(i, 3) * 1.2)); p.x += Math.cos(a) * d; p.z += Math.sin(a) * d; o.push({p, r: .35 + j * 1.1, a: .17 * (1 - j / 1.5), w: hsh(i, 4) * 6}); } return o; };
export const SHOTS = [
  {t: 0, wave: 1, hide: [0], sim: [5, 0], empty: fall, puffs, bang: LAND, look: t => .62 - .2 * sm(t / LAND), k: [[0, 1052.9, 1.3, .9, AT, 0, 2.2, 76], [LAND, 1053.2, 1.2, 1.2, AT, 0, 1.5, 62], [2.35, 1053.0, 1.1, 1.3, AT, 0, 1.4, 60]]},
  {t: 2.35, wave: 1, hide: [0], sim: [5, 0], empty: fall, puffs, k: [[2.35, 1051.9, 2.9, 1.9, AT, 0, 1.05, 56], [3.75, 1052.3, .9, 2.2, AT, 0, 1.05, 50]]},
  {t: 3.75, wave: 1000, sim: [0, .415], empty: fall, blur: .12, k: [[3.75, 1052.9, .5, 1.9, 1046, 0, 1.9, 56], [6.6, 1053.5, .5, 2.5, 1046, 0, 1.5, 62]], dust: .5},
];
SHOTS.forEach(s => { s.time = t => s.sim[0] + (t - s.t) * s.sim[1]; });
export const view = (s, t, api) => { const {place, V, get} = api, K = s.k; let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++; const a = K[i], b = K[i + 1], u = sm((t - a[0]) / (b[0] - a[0])), m = a.map((v, j) => mix(v, b[j], u)), j = .03 + (s.bang && t > s.bang ? .5 * Math.exp(-(t - s.bang) * 7) : 0); let p, l;
  if (s.chase) { const A = V(); get(s.chase.j, undefined, A, {set() { return this; }, slerp() { return this; }}); p = A.clone().add(V(m[1], m[2], m[3])); l = A.add(V(0, m[6], 0)); } else { p = place(m[1], m[2], m[3]); l = place(m[4], m[5], m[6]); if (s.look) l.lerp(s.empty(t, api).p, s.look(t)); }
  p.x += Math.sin(t * 9.1) * j + Math.sin(t * 43) * j * .5; p.y += Math.sin(t * 11.3) * j + Math.sin(t * 59) * j * .5; l.y += Math.sin(t * 8.9) * j; return {p, l, fov: m[7] + 7 * Math.exp(-(t - s.t) * 9) * (s.t > 0), blur: (s.blur ?? .2) + .5 * Math.exp(-(t - s.t) * 9) * (s.t > 0)}; };
