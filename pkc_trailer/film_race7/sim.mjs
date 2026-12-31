// The jump, really simulated: node sim.mjs n seed hold seconds out -> positions and turns of every kart, 30 pictures a second
import {writeFileSync} from 'fs';
import {CIRCUITS} from '../sito/src/game/sim.js';
const [n, seed, T, out, v0 = 29] = process.argv.slice(2).map((x, i) => i === 3 ? x : +x), C = CIRCUITS.steam, {X, Z, DX, DZ, LEN} = C.track, F = C.F;
let r = seed; const rnd = () => { r = (r * 48271) % 2147483647; return r / 2147483647; };
const DECK = i => i >= 1021 && i < 1063 || i >= 1073 && i < 1115 || i >= 969 && i < 1011 || i >= 1125 && i < 1167, HALF = 7.75, R = 1.18, G = 24, dt = 1 / 120, clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const at = (s, off) => { const i = Math.floor(s), f = (s - i) * LEN[i]; return [X[i] + DX[i] * f - DZ[i] * off, C.level(i, f), Z[i] + DZ[i] * f + DX[i] * off]; };
const K = []; // rows from the ramp backwards
{ const lanes = n === 1 ? [0] : n <= 10 ? [-3, 3, 0] : [-6.0, -3.6, -1.2, 1.2, 3.6, 6.0], gap = n === 1 ? 0 : n <= 10 ? 1.7 : n <= 100 ? 1.5 : 1.06, first = n === 1 ? 1046 : n <= 10 ? 1046 : n <= 100 ? 1050 : 1037;
  for (let k = 0; k < n; k++) { const row = Math.floor(k / lanes.length), s = first - row * gap - rnd() * (n > 100 ? .10 : .3) - (n > 100 ? [0, .55, .2, .8, .35, .65][k % 6] : (k % 2) * .3); K.push({id: k, s0: s, lane: lanes[k % lanes.length] + (rnd() - .5) * (n > 100 ? .15 : .5), v0: v0 + (rnd() - .5) * (n > 100 ? 0 : 3), wait: true, m: 0, made: 0, off: 0, i: 0, x: 0, y: -999, z: 0, vx: 0, vy: 0, vz: 0, yaw: 0, q: [0, 0, 0, 1], w: [0, 0, 0], air: 0, rest: 0}); } }
const spawn = k => { const s = Math.max(969.5, k.s0), p = at(s, k.lane); k.x = p[0]; k.y = p[1]; k.z = p[2]; k.i = Math.floor(s); k.vx = DX[k.i] * k.v0 * .8; k.vz = DZ[k.i] * k.v0 * .8; k.yaw = Math.atan2(-DX[k.i], -DZ[k.i]); k.wait = false; };
const find = k => { let i = k.i; for (let c = 0; c < 8; c++) { const a = (k.x - X[i]) * DX[i] + (k.z - Z[i]) * DZ[i]; if (a >= LEN[i] && i < 1172) i++; else if (a < 0 && i > 969) i--; else break; } k.i = i; k.al = clamp((k.x - X[i]) * DX[i] + (k.z - Z[i]) * DZ[i], 0, LEN[i]); k.off = -(k.x - X[i]) * DZ[i] + (k.z - Z[i]) * DX[i]; };
const mul = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
const drive = (yaw, pitch, roll) => { const s = Math.sin, c = Math.cos; return mul(mul([0, s(yaw / 2), 0, c(yaw / 2)], [s(pitch / 2), 0, 0, c(pitch / 2)]), [0, 0, s(roll / 2), c(roll / 2)]); };
const loose = (k, w) => { if (k.m) return; k.m = 1; k.w = [(rnd() - .5) * w, (rnd() - .5) * w * .7, (rnd() - .5) * w]; k.t1 = 0; };
const LIP = 1057, flyY = s => { const Y0 = C.track.Y[1010] + .95, Y1 = C.track.Y[1021], u = (s - 1011) / 10; return Y0 + (Y1 - Y0) * u + 4 * u * (1 - u) * 2.2; };
const river = (k, t) => { const s = k.s0 + t * k.v0 / 2.5 + .35 * Math.sin(t * 1.3 + k.lane + k.id * .01), o = k.lane + .28 * Math.sin(t * 1.7 + k.id * 2.1); k.wait = s < 960; if (k.wait) return; const p = at(s, o); k.x = p[0]; k.y = s >= 1011 && s < 1021 ? flyY(s) : p[1]; k.z = p[2]; k.i = Math.floor(s); k.vx = DX[k.i] * k.v0; k.vz = DZ[k.i] * k.v0; k.vy = 0; k.yaw = Math.atan2(-DX[k.i], -DZ[k.i]) + .05 * Math.sin(t * 1.7 + k.id * 2.1 + 1.5); k.p = s >= 1011 && s < 1021 ? .25 - (s - 1011) * .055 : 0; k.q = drive(k.yaw, k.p, .02 * Math.sin(t * 23 + k.id)); if (s >= LIP) k.free = 1; };
const frames = Math.round(T * 30), buf = new Float32Array(frames * n * 7), stat = [], grid = new Map(), key = (a, b) => a * 4096 + b;
const crowded = n > 100;
if (!crowded) for (const k of K) { spawn(k); k.free = 1; }
for (let f = 0; f < frames; f++) {
  for (let u = 0; u < 4; u++) {
    if (crowded) for (const k of K) if (!k.free) river(k, f / 30 + u / 120);
    grid.clear(); for (const k of K) if (!k.wait) { const g = key(Math.floor(k.x / 2.6) + 2000, Math.floor(k.z / 2.6) + 2000); let l = grid.get(g); if (!l) grid.set(g, l = []); l.push(k); }
    // bumps
    for (const k of K) if (!k.wait) { const a0 = Math.floor(k.x / 2.6) + 2000, b0 = Math.floor(k.z / 2.6) + 2000; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const o of grid.get(key(a0 + a, b0 + b)) || []) if (o.id > k.id && (k.free || o.free)) { let dx = o.x - k.x, dy = o.y - k.y, dz = o.z - k.z, d = dx * dx + dy * dy + dz * dz; if (d > 4 * R * R || d < 1e-6) continue; d = Math.sqrt(d); dx /= d; dy /= d; dz /= d; const flat = !k.m && !o.m && !k.air && !o.air; if (flat) { dy = 0; } const p = (2 * R - d) * .5 * (flat ? .35 : .5); k.x -= dx * p; k.y -= dy * p; k.z -= dz * p; o.x += dx * p; o.y += dy * p; o.z += dz * p; const v = (o.vx - k.vx) * dx + (o.vy - k.vy) * dy + (o.vz - k.vz) * dz; if (v < 0) { const j = -v * .62; k.vx -= dx * j; k.vy -= dy * j; k.vz -= dz * j; o.vx += dx * j; o.vy += dy * j; o.vz += dz * j; const sf = q => q.i < 1062 && !(q.air > .3); if (-v > 7 || (k.air || o.air) && -v > 3) { if (!sf(k)) loose(k, 3 - v * .5); if (!sf(o)) loose(o, 3 - v * .5); } } } }
    for (const k of K) { if (k.wait || !k.free) continue; find(k); const on = DECK(k.i), y = C.level(k.i, k.al), half = HALF, over = on && Math.abs(k.off) < half + .5 && k.y > y - 1.4;
      k.vy -= G * dt; k.x += k.vx * dt; k.y += k.vy * dt; k.z += k.vz * dt;
      if (over && k.y <= y + .02) { const hit = -k.vy; k.y = y; const i = k.i, up = k.m ? 0 : Math.max(0, (C.level(i, Math.min(LEN[i], k.al + .5)) - C.level(i, k.al)) / Math.min(.5, LEN[i] - k.al + 1e-3)) * Math.hypot(k.vx, k.vz) * (C.E.rise[i] > 0 ? 1 : 0);
        if (!k.m) { if (k.air > .25) { k.land = Math.min(1, hit / 16); if (hit > 17 && rnd() < (crowded ? .5 : .12)) { loose(k, 9); k.vy = hit * .25; } } k.air = 0; k.vy = Math.max(0, Math.min(9, up)); if (i >= 1075 && !k.made) k.made = f / 30;
          // the driver: along the road, in the lane, foot down
          const lane = k.i >= 1073 ? clamp(k.lane, -6, 6) : k.lane, va = k.vx * DX[i] + k.vz * DZ[i], vr = -k.vx * DZ[i] + k.vz * DX[i], a = clamp(k.v0 - va, -8 * dt, 17 * dt), w = clamp((lane - k.off) * 1.6, -5, 5), nv = va + a, nr = vr + (w - vr) * Math.min(1, dt * 7); k.vx = DX[i] * nv - DZ[i] * nr; k.vz = DZ[i] * nv + DX[i] * nr; k.yaw = Math.atan2(-(DX[i] * Math.max(8, nv) - DZ[i] * nr), -(DZ[i] * Math.max(8, nv) + DX[i] * nr)); }
        else { k.vy = hit > 2.5 ? hit * .32 : 0; const g = Math.exp(-dt * 1.5); k.vx *= g; k.vz *= g; if (hit > 2.5) k.w = k.w.map(v => v * .7 + (rnd() - .5) * hit * .5); else k.w = k.w.map(v => v * Math.exp(-dt * 5)); k.flat = 1; if (i >= 1075 && !k.made) k.made = 0; }
        if (Math.abs(k.off) > half && !k.m) { const m = Math.sign(k.off), e = Math.abs(k.off) - half; k.x += DZ[i] * m * e; k.z -= DX[i] * m * e; const o = m * (-k.vx * DZ[i] + k.vz * DX[i]); if (o > 0) { k.vx += DZ[i] * m * o * 1.3; k.vz -= DX[i] * m * o * 1.3; } } }
      else { k.air += dt; k.flat = 0; if (!k.m && k.i >= 1063 && k.i < 1075 && k.y < C.track.Y[1073] - 1.6) loose(k, 7); if (!k.m && k.i >= 1115 && k.air > 1.2) loose(k, 5); }
      if (k.m) { const [a, b, c] = k.w, l = Math.hypot(a, b, c); if (l > 1e-4) { const s = Math.sin(l * dt / 2) / l; k.q = mul([a * s, b * s, c * s, Math.cos(l * dt / 2)], k.q); }
        if (k.flat) { // come to rest on the wheels, on the back or on a side
          const q = k.q, uy = 1 - 2 * (q[0] * q[0] + q[2] * q[2]), ux = 2 * (q[0] * q[1] - q[3] * q[2]), uz = 2 * (q[1] * q[2] + q[3] * q[0]), t = uy > 0 ? 1 : -1, ax = uz * t, az = -ux * t, p = Math.min(1, dt * 9); k.q = mul([-ax * p * .5 * -1, 0, -az * p * .5 * -1, 1], q); k.up = uy; } const h = Math.hypot(...k.q); k.q = k.q.map(v => v / h); }
      else { const h = Math.hypot(k.vx, k.vz), pt = k.air > .02 ? Math.atan2(k.vy, Math.max(12, h)) * .75 : (k.i >= 1057 && k.i < 1063 ? .08 : 0); k.p = (k.p || 0) + (pt - (k.p || 0)) * Math.min(1, dt * 9); k.q = drive(k.yaw, k.p, 0); }
    }
  }
  let jumped = 0, made = 0, fell = 0; const y3 = C.track.Y[1073];
  K.forEach((k, j) => { const o = (f * n + j) * 7, flip = k.m && k.flat && k.up < 0 ? 1.55 : 0; k.lift = (k.lift || 0) + (flip - (k.lift || 0)) * .25; buf[o] = k.x; buf[o + 1] = k.wait ? -999 : k.y + k.lift; buf[o + 2] = k.z; buf.set(k.q, o + 3); if (!k.wait && k.i >= 1063) jumped++; if (k.made) made++; if (!k.made && k.i >= 1063 && k.y < y3 - 4) fell++; }); stat.push([jumped, made, fell]);
}
writeFileSync(out, Buffer.from(buf.buffer)); writeFileSync(out + '.json', JSON.stringify({n, frames, stat})); console.log(n, 'end', stat.at(-1), [1, 2, 3, 4, 5, 6, 8, 10, 14, 18, 24, 30].filter(s => s * 30 < frames).map(s => s + 's:' + stat[s * 30]).join('  '));
