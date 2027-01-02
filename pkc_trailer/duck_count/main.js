// "Count the blue karts": a pack runs past the camera on the village track, and one driver is a rubber duck.
import * as THREE from 'three';
import {Pixel} from '@site/pixel.js';
import {Kart, loadKart} from '@site/kart.js';
import {defaults} from '@site/options.js';
import * as piston from '@site/game/piston/world.js';
import {CIRCUITS} from '@site/game/sim.js';
import {path} from '@site/game/path.js';
import {Real} from '@site/game/piston/real.js';
import {lit} from '@site/game/piston/mat.js';
import PLAN from './plan.json';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), C = CIRCUITS.piston, {place, mod} = path(C), SIZE = 1.5, X = window.X = {};
const wr = a => Math.atan2(Math.sin(a), Math.cos(a)), dirAt = s => { const a = place(s + .6), b = place(s - .6); return Math.atan2(-(a.x - b.x), -(a.z - b.z)); }, bend = s => { let k = 0; for (let i = -2; i <= 2; i++) k += wr(dirAt(s + 2.5 + i) - dirAt(s - 1.5 + i)) / 5; return k; };
function duck() { const g = new THREE.Group(), y = new THREE.MeshStandardMaterial({color: '#FFD21F', roughness: .28}), o = new THREE.MeshStandardMaterial({color: '#FF7A1A', roughness: .35}), k = new THREE.MeshStandardMaterial({color: '#0b0b12', roughness: .1}), w = new THREE.MeshStandardMaterial({color: '#fff', roughness: .3}), S = (m, r, p, s = [1, 1, 1]) => { const q = new THREE.Mesh(new THREE.SphereGeometry(r, 28, 20), m); q.position.set(...p); q.scale.set(...s); q.castShadow = true; g.add(q); return q; };
  S(y, .30, [0, .40, .30], [1, .92, 1.15]); S(y, .11, [0, .58, .64], [.8, 1.2, 1]).rotation.x = -.6; for (const m of [-1, 1]) { S(y, .17, [m * .28, .44, .30], [.45, .8, 1.25]).rotation.z = m * -.25; S(w, .055, [m * .105, .93, -.02]); S(k, .036, [m * .115, .935, -.062]); } S(y, .225, [0, .86, .14]); S(o, .11, [0, .80, -.12], [1.15, .38, 1.0]); S(o, .09, [0, .765, -.10], [1.05, .3, .9]); return g; }
window.boot = async (w, h) => {
  loadKart(await (await fetch('assets/kart.json')).json());
  const px = new Pixel(document.querySelector('canvas'), {rows: 270}); px.box = () => ({width: w, height: h});
  const W = await piston.buildWorld(px.r, f => 'assets/piston/' + f, () => {}), film = new Real(px, false, true); film.pace = () => {}; W.pixel?.(false); W.air?.set?.('sun', true);
  film.resize = () => { if (film.w !== w) { film.w = w; film.h = h; film.r.setPixelRatio(1); film.r.setSize(w, h, false); film.rt.setSize(w, h); film.a.setSize(w >> 2, h >> 2); film.b.setSize(w >> 2, h >> 2); film.R?.size?.(w, h); } return true; };
  const dress = k => { k.scale.setScalar(SIZE); k.rotation.order = 'YXZ'; const seen = new Set(); k.traverse(o => { if (o.material?.isMeshStandardMaterial && !seen.has(o.material)) { seen.add(o.material); lit(o.material, {key: 'kart'}); } }); W.scene.add(k); return k; };
  const K = PLAN.karts.map(q => { const k = new Kart('', {...defaults({color: 'silver'}), finish: 'gloss', ...q.look}); if (q.duck) { k.head.visible = false; k.body.children.slice(6).forEach(o => { if (o.isMesh) o.visible = false; }); const d = duck(); d.scale.setScalar(.86); k.body.add(d); k.duck = d; } k.glow.visible = false; return dress(k); });
  const cam = new THREE.PerspectiveCamera(60, w / h, .1, 1500); cam.userData.shift = [0, 0]; Object.assign(X, {W, film, cam, K, THREE});
  window.shot = (t, draw = true) => { const F = PLAN.frames[Math.min(PLAN.frames.length - 1, Math.max(0, Math.round(t * 30)))], out = [];
    K.forEach((k, i) => { const [s, off] = F.k[i], [s1, o1] = F.n[i], p = place(s, off, .06), a = place(s + 1.2, off + (o1 - off) * 1.2 / Math.max(.05, s1 - s)), b = place(s - .3, off), st = bend(s), d = Math.atan2(-(a.x - b.x), -(a.z - b.z)); k.visible = Math.abs(s - F.c[0]) < 70; k.position.copy(p); k.rotation.set(Math.atan2(a.y - b.y, Math.hypot(a.x - b.x, a.z - b.z)), d + st * .35, 0); k.body.position.y = Math.abs(Math.sin(F.T * 31 + i * 2)) * .012; k.body.rotation.z = -st * .12 + Math.sin(F.T * 23 + i) * .008; k.drive(s * 2.5 / SIZE, Math.max(-1, Math.min(1, st * 2))); if (k.duck) { k.duck.rotation.z = Math.sin(F.T * 7) * .07; k.duck.rotation.y = F.look || 0; } });
    const [cs, co, ch, ls, lo, lh, fov] = F.c; if (F.on === undefined) { cam.position.copy(place(cs, co, ch)); cam.lookAt(place(ls, lo, lh)); } else { const k = K[F.on], a = F.orb, q = V(Math.sin(a[0]) * a[1], a[2], Math.cos(a[0]) * a[1]).applyAxisAngle(V(0, 1, 0), dirAt(F.k[F.on][0])); cam.position.copy(k.position).add(q); cam.lookAt(k.position.clone().add(V(0, a[3], 0))); } cam.position.y += Math.sin(F.T * 47) * .006; cam.fov = fov; cam.aspect = w / h; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    W.update(Math.max(.001, F.dt), 40 + F.T, cam.position, K[0].position, {i: mod(Math.floor(cs)), v: 25, vx: 0, vz: 0}); if (!draw) return 1;
    K.forEach((k, i) => { const p = k.position.clone().add(V(0, .9, 0)), z = p.distanceTo(cam.position); p.project(cam); out.push([(p.x * .5 + .5) * w, (.5 - p.y * .5) * h, +z.toFixed(1), p.z < 1 && k.visible ? 1 : 0]); });
    const m = film.mix.uniforms; m.e.value = W.air.exp ?? 1; m.warm.value = W.air.warm ?? 0; m.speed.value = F.blur || 0; film.render(W.scene, cam); return [document.querySelector('canvas').toDataURL('image/jpeg', .95).split(',')[1], out]; };
  return 'ok';
};
