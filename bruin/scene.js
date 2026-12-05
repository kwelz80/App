// Bruin mascot scene for the NBHS Media Center reel.
// Everything here is built from primitives: no downloaded models or textures.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const LAYOUT = new URLSearchParams(location.search).get('layout') || 'v'; // 'v' 9:16, 'h' 16:9
const W = LAYOUT === 'h' ? 1920 : 1080, H = LAYOUT === 'h' ? 1080 : 1920, BPM = 128, B = 60 / BPM;
const SCENE_A = [0, 16], SCENE_B = [16, 28], SCENE_C = [28, 36]; // in beats

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.setClearColor(0x000000, 0);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(35, W / H, 0.1, 100);

// ---------- lights ----------
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a6d5a, 1.5));
const sun = new THREE.DirectionalLight(0xfff1df, 2.6);
sun.position.set(2.5, 6.5, 5);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -4; sun.shadow.camera.right = 4;
sun.shadow.camera.top = 5; sun.shadow.camera.bottom = -3;
sun.shadow.bias = -0.0004; sun.shadow.radius = 4;
scene.add(sun);
const rim = new THREE.DirectionalLight(0xd6e4ff, 1.4);
rim.position.set(-4, 4, -4);
scene.add(rim);
const fill = new THREE.DirectionalLight(0xffe6cc, 0.6);
fill.position.set(-3, 2, 5);
scene.add(fill);

const ground = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShadowMaterial({ opacity: 0.3 }));
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

// ---------- helpers ----------
const M = (color, rough = 0.7, metal = 0, extra = {}) =>
  new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, ...extra });
const MP = (opts) => new THREE.MeshPhysicalMaterial(opts);
function mesh(geo, mat, parent, pos = [0, 0, 0], rot = [0, 0, 0], scl = [1, 1, 1]) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(...pos); m.rotation.set(...rot); m.scale.set(...scl);
  m.castShadow = true; m.receiveShadow = true;
  parent.add(m);
  return m;
}
const group = (parent, pos = [0, 0, 0], rot = [0, 0, 0]) => {
  const g = new THREE.Group(); g.position.set(...pos); g.rotation.set(...rot); parent.add(g); return g;
};
const S = (r, w = 40, h = 28) => new THREE.SphereGeometry(r, w, h);
const RB = (w, h, d, r = 0.03) => new RoundedBoxGeometry(w, h, d, 4, r);
const CAP = (r, l) => new THREE.CapsuleGeometry(r, l, 10, 24);
const CYL = (rt, rb, h, seg = 40) => new THREE.CylinderGeometry(rt, rb, h, seg);
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const easeOut = (x) => 1 - Math.pow(1 - clamp01(x), 3);
const easeIn = (x) => Math.pow(clamp01(x), 3);
const easeInOut = (x) => { x = clamp01(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const lerp = (a, b, k) => a + (b - a) * k;

// ---------- palette ----------
const fur = M(0x9a6232, 0.92), furDark = M(0x6e4220, 0.92), furLight = M(0xe4c394, 0.88);
const hoodie = M(0x7d1d2a, 0.85), hoodieDark = M(0x5e141f, 0.85);
const glossBlack = MP({ color: 0x0c0c0c, roughness: 0.18, clearcoat: 1, clearcoatRoughness: 0.1 });
const whiteMat = M(0xffffff, 0.4);
const gold = M(0xe2b23c, 0.35, 0.6);
const pink = new THREE.MeshStandardMaterial({ color: 0xff8a8a, roughness: 0.8, transparent: true, opacity: 0.5 });

// ======================================================================
// BRUIN
// ======================================================================
const bear = group(scene);
const torso = group(bear);
const body = mesh(S(0.72, 48, 32), hoodie, torso, [0, 0.55, 0], [0, 0, 0], [1, 1.08, 0.88]);
mesh(RB(0.72, 0.26, 0.12, 0.05), hoodieDark, torso, [0, 0.33, 0.58], [-0.25, 0, 0]);
mesh(CYL(0.42, 0.5, 0.16), hoodieDark, torso, [0, 1.3, -0.02]); // hood collar
for (const sx of [-1, 1]) {
  mesh(CYL(0.018, 0.018, 0.32, 10), whiteMat, torso, [0.11 * sx, 1.08, 0.57], [-0.3, 0, 0.05 * sx]);
  mesh(S(0.03, 12, 10), whiteMat, torso, [0.11 * sx, 0.93, 0.62]);
}
const head = group(torso, [0, 1.66, 0.05]);
mesh(S(0.6, 56, 40), fur, head, [0, 0, 0], [0, 0, 0], [1.06, 0.95, 0.95]);
mesh(S(0.28), furLight, head, [0, -0.15, 0.46], [0, 0, 0], [1.25, 0.85, 0.95]);
mesh(S(0.085, 24, 18), glossBlack, head, [0, -0.05, 0.73], [0, 0, 0], [1.35, 0.9, 0.9]);
mesh(new THREE.TorusGeometry(0.075, 0.014, 8, 24, Math.PI), M(0x2a1608, 0.6), head, [0, -0.2, 0.71], [0.15, 0, Math.PI]);
const eyes = [];
for (const sx of [-1, 1]) {
  const e = group(head, [0.22 * sx, 0.1, 0.5]);
  mesh(S(0.075, 24, 18), glossBlack, e);
  mesh(S(0.022, 10, 8), new THREE.MeshBasicMaterial({ color: 0xffffff }), e, [0.025, 0.03, 0.065]);
  eyes.push(e);
  mesh(S(0.2), fur, head, [0.43 * sx, 0.43, -0.02], [0, 0, 0], [1, 1, 0.55]);
  mesh(S(0.12), furLight, head, [0.44 * sx, 0.43, 0.06], [0, 0, 0], [1, 1, 0.4]);
  mesh(S(0.07, 16, 12), pink, head, [0.36 * sx, -0.11, 0.47], [0, 0.4 * sx, 0], [1.3, 0.7, 0.3]);
  mesh(RB(0.12, 0.03, 0.03, 0.012), M(0x3b2210, 0.7), head, [0.22 * sx, 0.24, 0.53], [0, 0, -0.15 * sx]); // brows
}
const arms = {};
for (const sx of [-1, 1]) {
  const sh = group(torso, [0.6 * sx, 1.1, 0.05]);
  mesh(CAP(0.17, 0.42), hoodie, sh, [0, -0.32, 0]);
  mesh(CYL(0.18, 0.18, 0.08, 24), hoodieDark, sh, [0, -0.56, 0]);
  mesh(S(0.19), fur, sh, [0, -0.68, 0], [0, 0, 0], [1, 1.05, 1]);
  arms[sx] = sh;
}
const legs = {};
for (const sx of [-1, 1]) {
  const hip = group(torso, [0.3 * sx, 0.2, 0.12]);
  mesh(CAP(0.21, 0.28), fur, hip, [0, -0.25, 0]);
  mesh(S(0.21), fur, hip, [0, -0.5, 0.04], [0, 0, 0], [1, 0.85, 1.15]);
  mesh(S(0.14), furLight, hip, [0, -0.64, 0.04], [0, 0, 0], [0.85, 0.3, 0.95]);
  legs[sx] = hip;
}
bear.traverse((o) => { if (o.isMesh) o.castShadow = true; });

// ======================================================================
// PAW (the "thumb" that drops things in) with a white sticker outline
// ======================================================================
const outlineMat = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.BackSide });
function outlined(geo, mat, parent, pos, rot, scl, k = 1.12) {
  const m = mesh(geo, mat, parent, pos, rot, scl);
  const o = new THREE.Mesh(geo, outlineMat); o.scale.setScalar(k); m.add(o);
  return m;
}
const pawRig = group(scene);
const pawFur = M(0x7b4a22, 0.95);
outlined(CAP(0.2, 4.0), pawFur, pawRig, [0, 0, 2.2], [Math.PI / 2, 0, 0], [1, 1, 1], 1.12);
outlined(S(0.3), pawFur, pawRig, [0, 0, 0], [0, 0, 0], [1, 0.8, 1.05], 1.1);
const padMat = M(0xd98b8b, 0.6);
mesh(S(0.13), padMat, pawRig, [0, -0.2, 0.02], [0, 0, 0], [1.2, 0.45, 1.0]);
for (let i = 0; i < 4; i++) {
  const a = (i - 1.5) * 0.42;
  mesh(S(0.058), padMat, pawRig, [Math.sin(a) * 0.2, -0.18, -0.19 + Math.abs(a) * 0.09], [0, 0, 0], [1, 0.5, 1]);
  outlined(S(0.09), pawFur, pawRig, [Math.sin(a) * 0.2, -0.04, -0.23 + Math.abs(a) * 0.09], [0, 0, 0], [1, 0.85, 1], 1.15);
}
pawRig.visible = false;

// ======================================================================
// PROPS (all procedural)
// ======================================================================
function makeHeadphones() {
  const g = new THREE.Group();
  mesh(new THREE.TorusGeometry(0.66, 0.05, 14, 48, Math.PI), M(0x1a1a1a, 0.4), g, [0, 0.02, 0]);
  mesh(new THREE.TorusGeometry(0.66, 0.025, 10, 48, Math.PI), gold, g, [0, 0.02, 0.03]);
  for (const sx of [-1, 1]) {
    mesh(CYL(0.19, 0.19, 0.16), M(0x151515, 0.35), g, [0.66 * sx, -0.02, 0], [0, 0, Math.PI / 2]);
    mesh(CYL(0.13, 0.13, 0.03), hoodie, g, [0.75 * sx, -0.02, 0], [0, 0, Math.PI / 2]);
    mesh(new THREE.TorusGeometry(0.13, 0.012, 8, 32), gold, g, [0.765 * sx, -0.02, 0], [0, Math.PI / 2, 0]);
  }
  return g;
}
function makeShades() {
  const g = new THREE.Group();
  const lens = MP({ color: 0x101820, roughness: 0.05, metalness: 0.5, clearcoat: 1 });
  for (const sx of [-1, 1]) {
    mesh(CYL(0.14, 0.14, 0.035), lens, g, [0.2 * sx, 0, 0], [Math.PI / 2, 0, 0], [1.15, 1, 0.9]);
    mesh(new THREE.TorusGeometry(0.15, 0.018, 8, 32), M(0x0a0a0a, 0.3), g, [0.2 * sx, 0, 0.005], [0, 0, 0], [1.15, 0.9, 1]);
    mesh(RB(0.03, 0.03, 0.45, 0.01), M(0x0a0a0a, 0.3), g, [0.37 * sx, 0.03, -0.22]);
  }
  mesh(RB(0.14, 0.025, 0.025, 0.01), M(0x0a0a0a, 0.3), g, [0, 0.04, 0]);
  return g;
}
const bookColors = [0x2f6f73, 0xd9a431, 0x7d1d2a, 0x3d5a8a, 0x5d8a4a, 0xc0583a, 0x6b4e8a];
function makeBook(color, w = 0.5, h = 0.1, d = 0.36) {
  const g = new THREE.Group();
  mesh(RB(w, h, d, 0.02), M(color, 0.6), g);
  mesh(RB(w * 0.94, h * 0.78, d * 0.96, 0.01), M(0xf3ead6, 0.9), g, [0.02, 0, 0]);
  mesh(RB(0.025, h * 1.02, d * 1.01, 0.01), gold, g, [-w * 0.42, 0, 0]);
  return g;
}
function makeBookStack() {
  const g = new THREE.Group();
  [0x2f6f73, 0xd9a431, 0x7d1d2a].forEach((c, i) => {
    const b = makeBook(c, 0.52 - i * 0.04, 0.1, 0.38 - i * 0.02);
    b.position.y = 0.05 + i * 0.1; b.rotation.y = [0.1, -0.15, 0.25][i]; g.add(b);
  });
  return g;
}
function makeLaptop() {
  const g = new THREE.Group();
  const alu = M(0xb9bcc2, 0.3, 0.8);
  mesh(RB(0.74, 0.04, 0.5, 0.015), alu, g, [0, 0.02, 0]);
  const lid = group(g, [0, 0.03, 0.24], [0.28, 0, 0]);
  mesh(RB(0.74, 0.5, 0.03, 0.015), alu, lid, [0, 0.25, 0]);
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.66, 0.42),
    new THREE.MeshBasicMaterial({ color: 0x8fd3ff }));
  screen.position.set(0, 0.25, -0.017); screen.rotation.y = Math.PI; lid.add(screen);
  mesh(CYL(0.09, 0.09, 0.006), hoodie, lid, [0, 0.27, 0.017], [Math.PI / 2, 0, 0]); // paw sticker
  for (const [x, y, r] of [[0, 0.255, 0.035], [-0.04, 0.3, 0.015], [0, 0.31, 0.015], [0.04, 0.3, 0.015]])
    mesh(CYL(r, r, 0.006, 16), whiteMat, lid, [x, y, 0.02], [Math.PI / 2, 0, 0]);
  g.userData.light = new THREE.PointLight(0x9fd8ff, 0, 2.5); g.userData.light.position.set(0, 0.4, -0.5); g.add(g.userData.light);
  return g;
}
function makePlant(scale = 1) {
  const g = new THREE.Group();
  mesh(CYL(0.15, 0.11, 0.24), M(0xc0673d, 0.8), g, [0, 0.12, 0]);
  mesh(CYL(0.16, 0.16, 0.04), M(0xa85530, 0.8), g, [0, 0.24, 0]);
  const leaf = M(0x3f8f3a, 0.6);
  for (let i = 0; i < 9; i++) {
    const a = i * 2.4, tilt = 0.5 + (i % 3) * 0.25;
    const lg = group(g, [0, 0.26, 0], [0, a, 0]);
    mesh(S(0.09, 16, 12), leaf, lg, [0, 0.12 + (i % 3) * 0.05, 0.12], [tilt, 0, 0], [0.7, 0.18, 1.7]);
  }
  g.scale.setScalar(scale);
  return g;
}
function makeLamp() {
  const g = new THREE.Group();
  const metal = M(0x7d1d2a, 0.35, 0.4);
  mesh(CYL(0.16, 0.18, 0.04), metal, g, [0, 0.02, 0]);
  const arm1 = group(g, [0, 0.04, 0], [0, 0, -0.35]);
  mesh(CYL(0.02, 0.02, 0.55, 12), metal, arm1, [0, 0.275, 0]);
  const arm2 = group(arm1, [0, 0.55, 0], [0, 0, 1.4]);
  mesh(CYL(0.02, 0.02, 0.4, 12), metal, arm2, [0, 0.2, 0]);
  const shade = group(arm2, [0, 0.4, 0], [0, 0, 0.9]);
  mesh(CYL(0.05, 0.15, 0.18, 32), metal, shade, [0, -0.06, 0]);
  mesh(S(0.06, 16, 12), new THREE.MeshBasicMaterial({ color: 0xfff1b8 }), shade, [0, -0.13, 0]);
  const pl = new THREE.PointLight(0xffd59a, 0, 3); pl.position.set(0, -0.3, 0); shade.add(pl);
  g.userData.light = pl;
  return g;
}
function makePencilCup() {
  const g = new THREE.Group();
  mesh(CYL(0.08, 0.07, 0.18), M(0x2f6f73, 0.5), g, [0, 0.09, 0]);
  [[0.02, 0.0, 0xf2c230], [-0.03, 0.02, 0xd9534f], [0.0, -0.03, 0x4a7fd1]].forEach(([x, z, c], i) => {
    const p = group(g, [x, 0.2, z], [0.15 * (i - 1), 0, 0.12 * (i - 1)]);
    mesh(CYL(0.014, 0.014, 0.26, 6), M(c, 0.5), p, [0, 0.05, 0]);
    mesh(new THREE.ConeGeometry(0.014, 0.04, 6), M(0xf0d2a8, 0.7), p, [0, 0.2, 0]);
  });
  return g;
}
function makeGlobe() {
  const g = new THREE.Group();
  mesh(CYL(0.09, 0.11, 0.03), gold, g, [0, 0.015, 0]);
  mesh(CYL(0.012, 0.012, 0.12, 8), gold, g, [0, 0.08, 0]);
  const ball = group(g, [0, 0.27, 0], [0, 0, 0.4]);
  mesh(S(0.15), M(0x3b7fc4, 0.4), ball);
  for (const [a, b, s] of [[0.5, 0.3, 0.07], [2.2, -0.2, 0.09], [4.0, 0.5, 0.06], [3.1, -0.6, 0.05]])
    mesh(S(s, 16, 12), M(0x5fa14e, 0.6), ball, [0.13 * Math.cos(a) * Math.cos(b), 0.13 * Math.sin(b), 0.13 * Math.sin(a) * Math.cos(b)], [0, 0, 0], [1, 0.6, 1]);
  mesh(new THREE.TorusGeometry(0.18, 0.01, 8, 32, Math.PI * 1.2), gold, ball, [0, 0, 0], [0, Math.PI / 2, -0.3]);
  return g;
}
function makePillow() {
  const g = new THREE.Group();
  mesh(S(0.3, 32, 20), M(0xe2b23c, 0.9), g, [0, 0, 0], [0, 0, 0], [1, 0.95, 0.4]);
  mesh(S(0.08, 16, 12), M(0xc99a2e, 0.9), g, [0, 0, 0.11], [0, 0, 0], [1, 1, 0.3]);
  return g;
}
function makeOpenBook() {
  const g = new THREE.Group();
  for (const sx of [-1, 1]) {
    const half = group(g, [0, 0, 0], [0, 0.45 * sx, 0]);
    mesh(RB(0.36, 0.5, 0.025, 0.01), M(0x2f6f73, 0.6), half, [0.18 * sx, 0, -0.012]);
    mesh(RB(0.33, 0.46, 0.03, 0.005), M(0xf6efe0, 0.9), half, [0.17 * sx, 0, 0.01]);
  }
  return g;
}
function makeBlanket() {
  const g = new THREE.Group();
  const knit = M(0xf2e6cf, 0.95);
  mesh(RB(1.15, 0.08, 0.8, 0.04), knit, g);
  for (let i = -2; i <= 2; i++) mesh(RB(0.06, 0.09, 0.81, 0.02), M(0x7d1d2a, 0.95), g, [i * 0.22, 0.001, 0]);
  return g;
}
function makeFairyLights() {
  const g = new THREE.Group();
  const pts = [];
  for (let i = 0; i <= 40; i++) { const x = -1.1 + 2.2 * i / 40; pts.push(new THREE.Vector3(x, -0.35 * (1 - (x / 1.1) ** 2), 0)); }
  const curve = new THREE.CatmullRomCurve3(pts);
  mesh(new THREE.TubeGeometry(curve, 60, 0.008, 6), M(0x2a2a2a, 0.6), g);
  g.userData.bulbs = [];
  for (let i = 0; i < 13; i++) {
    const p = curve.getPoint((i + 0.5) / 13);
    const m = new THREE.Mesh(S(0.035, 12, 10), new THREE.MeshBasicMaterial({ color: 0xffc46b }));
    m.position.copy(p).add(new THREE.Vector3(0, -0.03, 0)); g.add(m); g.userData.bulbs.push(m);
  }
  return g;
}

// ---------- environment sets ----------
const setA = group(scene); // study table
const tableTopY = 1.19;
mesh(RB(2.3, 0.08, 1.2, 0.02), M(0xdedbd4, 0.55), setA, [0, 1.15, 1.15]);
mesh(RB(2.3, 0.03, 1.2, 0.01), M(0x2b2b2b, 0.5), setA, [0, 1.1, 1.15]);
for (const [x, z] of [[-1.05, 0.65], [1.05, 0.65], [-1.05, 1.65], [1.05, 1.65]])
  mesh(CYL(0.035, 0.035, 1.1, 12), M(0x1e1e1e, 0.4, 0.5), setA, [x, 0.55, z]);

// black stacking chair like the ones in the room
const chairMat = M(0x1f2329, 0.5);
mesh(RB(0.9, 0.07, 0.8, 0.03), chairMat, setA, [0, 0.38, 0.05]);
mesh(RB(0.9, 0.6, 0.06, 0.03), chairMat, setA, [0, 0.85, -0.42], [-0.1, 0, 0]);
for (const [x, z] of [[-0.4, 0.4], [0.4, 0.4], [-0.4, -0.35], [0.4, -0.35]])
  mesh(CYL(0.025, 0.025, 0.38, 10), M(0x9aa0a6, 0.3, 0.8), setA, [x, 0.19, z]);

const setB = group(scene); // red armchair
const red = M(0x9e1f2c, 0.92), redDark = M(0x7c1622, 0.92);
mesh(RB(1.5, 0.36, 1.15, 0.12), red, setB, [0, 0.5, 0.05]);
mesh(RB(1.5, 1.15, 0.36, 0.14), redDark, setB, [0, 1.05, -0.5], [-0.12, 0, 0]);
for (const sx of [-1, 1]) {
  mesh(RB(0.32, 0.62, 1.2, 0.12), red, setB, [0.75 * sx, 0.72, 0.05]);
  for (const z of [-0.4, 0.5]) mesh(CYL(0.04, 0.03, 0.3, 10), M(0x2b1a10, 0.6), setB, [0.7 * sx, 0.15, z]);
}
const setC = group(scene); // nothing physical; stacks are in the footage

// ---------- items with drop beats ----------
// parentFn returns the object to attach to; pos is local to that parent.
const items = [];
function addItem(obj, beat, parent, pos, rot = [0, 0, 0], sc = 1, set = 'A') {
  obj.visible = false; obj.position.set(...pos); obj.rotation.set(...rot); obj.scale.setScalar(sc);
  parent.add(obj);
  obj.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  items.push({ obj, beat, parent, pos: new THREE.Vector3(...pos), sc, set });
  return obj;
}
// Scene A: at the study table
const headphones = makeHeadphones();
const shades = makeShades();
addItem(headphones, 0, head, [0, 0.03, -0.02], [0, 0, 0], 1, 'ALL');
addItem(shades, 2, head, [0, 0.11, 0.62], [0, 0, 0], 1, 'ALL');
addItem(makeBookStack(), 4, setA, [-0.65, tableTopY, 1.35], [0, 0.3, 0]);
const laptop = addItem(makeLaptop(), 6, setA, [0.35, tableTopY, 1.05], [0, -0.35, 0]);
addItem(makePlant(), 8, setA, [-0.85, tableTopY, 0.8]);
addItem(makePencilCup(), 10, setA, [-0.2, tableTopY, 1.55]);
const lamp = addItem(makeLamp(), 12, setA, [0.8, tableTopY, 0.72], [0, -2.2, 0]);
addItem(makeGlobe(), 14, setA, [0.72, tableTopY, 1.55], [0, 0, 0], 1);
// Scene B: chilling in the armchair
addItem(makePillow(), 16, setB, [-0.62, 1.15, -0.05], [0, 0.5, 0.3], 1, 'B');
const openBook = addItem(makeOpenBook(), 18, torso, [0, 1.12, 0.74], [-0.35, 0, 0], 1, 'B');
addItem(makeBlanket(), 20, setB, [0, 0.95, 0.45], [0.12, 0, 0], 1, 'B');
const lights = addItem(makeFairyLights(), 22, setB, [0, 3.15, -0.55], [0, 0, 0], 1, 'B');
addItem(makePlant(1.7), 24, setB, [1.08, 0, 0.95], [0, 0, 0], 1, 'B');
const armBooks = new THREE.Group();
[0x3d5a8a, 0xc0583a].forEach((c, i) => { const b = makeBook(c, 0.42, 0.09, 0.3); b.position.y = 0.045 + i * 0.09; b.rotation.y = i * 0.3; armBooks.add(b); });
addItem(armBooks, 26, setB, [0.75, 1.03, 0.25], [0, 0.2, 0], 1, 'B');
// Scene C: grabbing books in the stacks
const stack = group(torso, [0, 0.66, 0.86]);
// ---- hand-drawn spine + cover art (canvas), one per caption ----
function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d'); draw(g, w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}
const FONT = (px, wt = 900) => `${wt} ${px}px Inter, "DejaVu Sans", Arial, sans-serif`;
function outlinedText(g, txt, x, y, px, fill, stroke = '#111', lw = 10) {
  g.font = FONT(px); g.textAlign = 'center'; g.textBaseline = 'middle';
  g.lineJoin = 'round'; g.lineWidth = lw; g.strokeStyle = stroke; g.strokeText(txt, x, y);
  g.fillStyle = fill; g.fillText(txt, x, y);
}
function burst(g, cx, cy, r1, r2, n, color) {
  g.beginPath();
  for (let i = 0; i < n * 2; i++) {
    const a = i * Math.PI / n - Math.PI / 2, r = i % 2 ? r2 : r1;
    g.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r);
  }
  g.closePath(); g.fillStyle = color; g.fill(); g.lineWidth = 6; g.strokeStyle = '#111'; g.stroke();
}
function halftone(g, w, h, color, step = 22) {
  g.fillStyle = color;
  for (let y = 0; y < h; y += step) for (let x = (y / step) % 2 ? step / 2 : 0; x < w; x += step) {
    g.beginPath(); g.arc(x, y, step * 0.22, 0, Math.PI * 2); g.fill();
  }
}
const BOOK_ART = [
  { // NEW
    spine: (g, w, h) => { g.fillStyle = '#FFD23F'; g.fillRect(0, 0, w, h); outlinedText(g, 'NEW ARRIVAL', w * 0.44, h / 2, 104, '#111', '#FFD23F', 0);
      burst(g, w * 0.9, h / 2, 88, 62, 12, '#E63946'); outlinedText(g, 'NEW', w * 0.9, h / 2 + 2, 44, '#fff', '#111', 6); },
    cover: (g, w, h) => { g.fillStyle = '#FFD23F'; g.fillRect(0, 0, w, h); halftone(g, w, h, 'rgba(255,140,0,0.35)', 30);
      burst(g, w / 2, h / 2, 220, 150, 14, '#E63946'); outlinedText(g, 'NEW!', w / 2, h / 2 + 6, 150, '#fff', '#111', 14); },
  },
  { // TRENDING
    spine: (g, w, h) => { g.fillStyle = '#FF3D7F'; g.fillRect(0, 0, w, h); outlinedText(g, 'TRENDING', w * 0.42, h / 2, 112, '#fff', '#7a0030', 10);
      g.fillStyle = '#FFD23F'; g.beginPath(); g.moveTo(w * 0.86, h * 0.86); g.lineTo(w * 0.86, h * 0.45); g.lineTo(w * 0.8, h * 0.45); g.lineTo(w * 0.9, h * 0.12);
      g.lineTo(w * 1.0, h * 0.45); g.lineTo(w * 0.94, h * 0.45); g.lineTo(w * 0.94, h * 0.86); g.closePath(); g.fill(); },
    cover: (g, w, h) => { g.fillStyle = '#FF3D7F'; g.fillRect(0, 0, w, h);
      g.strokeStyle = '#FFD23F'; g.lineWidth = 26; g.lineJoin = 'round'; g.beginPath();
      [[0.12, 0.8], [0.35, 0.58], [0.52, 0.68], [0.82, 0.25]].forEach(([x, y], i) => i ? g.lineTo(x * w, y * h) : g.moveTo(x * w, y * h)); g.stroke();
      g.fillStyle = '#FFD23F'; g.beginPath(); g.moveTo(0.9 * w, 0.14 * h); g.lineTo(0.7 * w, 0.2 * h); g.lineTo(0.86 * w, 0.38 * h); g.fill();
      outlinedText(g, '#1 PICK', w / 2, h * 0.9, 70, '#fff', '#7a0030', 10); },
  },
  { // GRAPHIC NOVEL
    spine: (g, w, h) => { g.fillStyle = '#2D7DD2'; g.fillRect(0, 0, w, h); halftone(g, w, h, 'rgba(255,255,255,0.18)', 18);
      outlinedText(g, 'GRAPHIC NOVEL', w / 2, h / 2, 100, '#FFD23F', '#111', 12); },
    cover: (g, w, h) => { g.fillStyle = '#fff'; g.fillRect(0, 0, w, h); g.lineWidth = 10; g.strokeStyle = '#111';
      const P = [[0.04, 0.05, 0.56, 0.45, '#2D7DD2'], [0.64, 0.05, 0.32, 0.45, '#FFD23F'], [0.04, 0.54, 0.38, 0.41, '#E63946'], [0.46, 0.54, 0.5, 0.41, '#7FC8A9']];
      P.forEach(([x, y, pw, ph, c]) => { g.fillStyle = c; g.fillRect(x * w, y * h, pw * w, ph * h); g.strokeRect(x * w, y * h, pw * w, ph * h); });
      halftone(g, w * 0.6, h * 0.5, 'rgba(0,0,0,0.12)', 20);
      burst(g, w * 0.32, h * 0.27, 120, 80, 10, '#FFD23F'); outlinedText(g, 'WHAM!', w * 0.32, h * 0.28, 64, '#E63946', '#111', 8);
      g.fillStyle = '#fff'; g.beginPath(); g.ellipse(w * 0.71, h * 0.74, 110, 60, 0, 0, Math.PI * 2); g.fill(); g.stroke();
      outlinedText(g, '!!', w * 0.71, h * 0.75, 70, '#111', '#fff', 0); },
  },
  { // MANGA
    spine: (g, w, h) => { g.fillStyle = '#fafafa'; g.fillRect(0, 0, w, h); g.fillStyle = '#E63946'; g.fillRect(0, 0, w * 0.2, h);
      outlinedText(g, 'VOL.1', w * 0.1, h / 2, 56, '#fff', '#E63946', 0); outlinedText(g, 'MANGA', w * 0.55, h / 2, 120, '#111', '#fafafa', 0);
      g.fillStyle = '#E63946'; g.beginPath(); g.arc(w * 0.92, h / 2, 34, 0, Math.PI * 2); g.fill(); },
    cover: (g, w, h) => { g.fillStyle = '#fafafa'; g.fillRect(0, 0, w, h);
      g.strokeStyle = 'rgba(0,0,0,0.55)'; g.lineWidth = 3;
      for (let i = 0; i < 70; i++) { const a = i / 70 * Math.PI * 2; g.beginPath(); g.moveTo(w / 2 + Math.cos(a) * 170, h / 2 + Math.sin(a) * 170); g.lineTo(w / 2 + Math.cos(a) * 600, h / 2 + Math.sin(a) * 600); g.stroke(); }
      // simple original character: round face, big eyes, spiky hair
      g.fillStyle = '#ffe2c6'; g.strokeStyle = '#111'; g.lineWidth = 6; g.beginPath(); g.ellipse(w / 2, h * 0.55, 120, 130, 0, 0, Math.PI * 2); g.fill(); g.stroke();
      g.fillStyle = '#222'; g.beginPath(); g.moveTo(w / 2 - 140, h * 0.5);
      for (let i = 0; i <= 8; i++) g.lineTo(w / 2 - 140 + i * 35, h * (i % 2 ? 0.2 : 0.33)); g.lineTo(w / 2 + 140, h * 0.5); g.closePath(); g.fill();
      for (const sx of [-1, 1]) { g.fillStyle = '#fff'; g.beginPath(); g.ellipse(w / 2 + 48 * sx, h * 0.58, 30, 40, 0, 0, Math.PI * 2); g.fill(); g.stroke();
        g.fillStyle = '#2D7DD2'; g.beginPath(); g.ellipse(w / 2 + 48 * sx, h * 0.6, 20, 28, 0, 0, Math.PI * 2); g.fill();
        g.fillStyle = '#fff'; g.beginPath(); g.arc(w / 2 + 42 * sx, h * 0.56, 8, 0, Math.PI * 2); g.fill(); }
      g.beginPath(); g.arc(w / 2, h * 0.68, 26, 0.15 * Math.PI, 0.85 * Math.PI); g.stroke();
      g.fillStyle = '#E63946'; g.fillRect(w * 0.06, h * 0.06, 90, 90); outlinedText(g, 'VOL.1', w * 0.06 + 45, h * 0.06 + 45, 28, '#fff', '#E63946', 0); },
  },
];
function makeArtBook(art, w = 0.9, h = 0.165, d = 0.56) {
  const spine = canvasTex(1100, 200, art.spine), cover = canvasTex(720, 500, art.cover);
  const pages = M(0xf3ead6, 0.9);
  const mats = [pages, M(0x333333, 0.6), new THREE.MeshStandardMaterial({ map: cover, roughness: 0.55 }),
    M(0x333333, 0.6), new THREE.MeshStandardMaterial({ map: spine, roughness: 0.5 }), pages];
  const g = new THREE.Group();
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mats);
  m.castShadow = true; m.receiveShadow = true; g.add(m);
  return g;
}
for (let i = 0; i < 4; i++) {
  const b = makeArtBook(BOOK_ART[i]);
  addItem(b, 28 + i * 2, stack, [((i * 37) % 7 - 3) * 0.012, 0.083 + i * 0.165, 0], [0, ((i * 53) % 9 - 4) * 0.035, 0], 1, 'C');
}

// ---------- per-scene configuration ----------
const SETS = { A: setA, B: setB, C: setC, E: setC };
const CAMS = {
  A: { pos: [0, 2.7, 10.8], look: [0, 2.05, 0.5], push: 0.8 },
  B: { pos: [0.45, 2.6, 11.0], look: [0, 2.1, 0], push: 0.8 },
  C: { pos: [0, 2.4, 10.4], look: [0, 1.75, 0], push: 1.4 },
};
const DROP = 2; // beats a paw drop lasts (in + out)

function sceneAt(beat) { return beat < SCENE_B[0] ? 'A' : beat < SCENE_C[0] ? 'B' : beat < 40 ? 'C' : 'E'; }
// widescreen cameras: panned right so the Bruin sits left and captions get the right third
const CAMS_H = {
  A: { pos: [1.25, 2.4, 7.4], look: [1.25, 1.82, 0.6], push: 0.6 },
  B: { pos: [1.35, 2.35, 7.7], look: [1.35, 2.08, 0], push: 0.6 },
  C: { pos: [1.05, 2.15, 6.6], look: [1.05, 1.72, 0], push: 0.9 },
  E: { pos: [1.2, 2.1, 6.3], look: [1.2, 1.66, 0], push: 0.4 },
};

const tmpV = new THREE.Vector3();
function pawPath(p, target, start) {
  // returns paw world position for phase p in [0,1]
  const hold = holdPoint(target, start);
  if (p < 0.4) {
    const k = easeOut(p / 0.4);
    const v = start.clone().lerp(hold, k); v.y += Math.sin(k * Math.PI) * 0.4; return v;
  }
  if (p < 0.55) { const v = hold.clone(); v.y -= 0.08 * Math.sin((p - 0.4) / 0.15 * Math.PI); return v; }
  const k = easeIn((p - 0.55) / 0.37);
  return hold.clone().lerp(start, k);
}

window.renderAt = function (t) {
  const beat = t / B;
  const sc = sceneAt(beat);
  const beatPhase = (beat % 1);
  for (const k in SETS) SETS[k].visible = false;
  SETS[sc].visible = true;
  const scI = sc === 'E' ? 'C' : sc;

  // ----- bear pose per scene -----
  bear.position.set(0, 0, 0); bear.rotation.set(0, 0, 0);
  torso.rotation.set(0, 0, 0);
  let armX = { '-1': -0.2, '1': -0.2 }, armZ = { '-1': -0.12, '1': 0.12 }, legX = -1.5;
  if (sc === 'A') {
    bear.position.set(0, 0.62, 0.05);
    armX = { '-1': -0.9, '1': -0.9 }; armZ = { '-1': 0.12, '1': -0.12 };
    const typing = t > (6 + 0.8) * B;
    if (typing) for (const s of [-1, 1]) armX[s] += 0.09 * Math.sin(t * 2 * Math.PI * 4 + (s > 0 ? Math.PI : 0)) - 0.05;
  } else if (sc === 'B') {
    bear.position.set(0, 0.86, 0.12);
    torso.rotation.x = -0.12;
    const read = easeInOut((t - (18 + 0.8) * B) / 0.3);
    for (const s of [-1, 1]) {
      armX[s] = lerp(-0.45, -1.45, read);
      armZ[s] = lerp(0.42 * s, -0.47 * s, read);
    }
  } else {
    bear.position.set(0, 0.46, 0);
    legX = 0;
    armX = { '-1': -1.0, '1': -1.0 }; armZ = { '-1': 0.42, '1': -0.42 };
    bear.rotation.y = 0.12 * Math.sin(t * 1.3);
  }
  for (const s of [-1, 1]) {
    arms[s].rotation.set(armX[s], 0, armZ[s]);
    legs[s].rotation.set(legX, 0, 0);
  }
  // vibing: nod on every beat, sway every two bars
  head.rotation.set(0.11 * Math.exp(-beatPhase * 5) - 0.03 + (sc === 'B' && t > 19 * B ? 0.1 : 0),
    0, 0.07 * Math.sin(2 * Math.PI * beat / 8));
  torso.rotation.z = 0.03 * Math.sin(2 * Math.PI * beat / 8 + 1);
  const breathe = 1 + 0.012 * Math.sin(t * 2.4);
  body.scale.set(1, 1.08 * breathe, 0.88);
  const blink = ((t + 0.4) % 2.9) < 0.11 ? 0.12 : 1;
  for (const e of eyes) e.scale.y = blink;

  // ----- items -----
  let activeDrop = null, lastLand = -1e9, lastLandItem = null;
  for (const it of items) {
    const inScene = it.set === 'ALL' || it.set === scI;
    if (!inScene) { it.obj.visible = false; continue; }
    const t0 = it.beat * B, p = (t - t0) / (DROP * B);
    if (p < 0) { it.obj.visible = false; continue; }
    it.obj.visible = true;
    if (p < 1) activeDrop = { it, p };
    if (p < 0.4) {
      // carried by the paw
      const target = it.parent.localToWorld(it.pos.clone());
      const pawPos = pawPath(p, target, pawStart(it));
      const carry = pawPos.clone().sub(holdPoint(target, pawStart(it)).sub(target));
      it.obj.position.copy(it.parent.worldToLocal(carry));
      it.obj.scale.setScalar(it.sc);
    } else {
      it.obj.position.copy(it.pos);
      const q = (p - 0.4) * DROP * B;
      const s = 1 + 0.22 * Math.exp(-q * 9) * Math.cos(q * 30);
      it.obj.scale.set(it.sc * (2 - s), it.sc * s, it.sc * (2 - s));
      if (t0 + 0.4 * DROP * B > lastLand) { lastLand = t0 + 0.4 * DROP * B; lastLandItem = it; }
    }
  }
  // bear reacts to each landing: squash + glance
  const q = t - lastLand;
  if (q >= 0 && q < 1.2) {
    const s = 0.035 * Math.exp(-q * 7) * Math.cos(q * 26);
    torso.scale.set(1 + s, 1 - s, 1 + s);
    if (lastLandItem && lastLandItem.parent !== head && lastLandItem.parent !== torso && lastLandItem.parent !== stack) {
      const wp = lastLandItem.parent.localToWorld(lastLandItem.pos.clone());
      head.rotation.y = Math.max(-0.5, Math.min(0.5, wp.x * 0.45)) * Math.exp(-q * 2.2);
    }
  } else torso.scale.set(1, 1, 1);

  // stack wobble in scene C
  const nBooks = items.filter((i) => i.set === 'C' && t > (i.beat + 0.8) * B).length;
  stack.rotation.z = 0.025 * nBooks * Math.sin(t * 7.5);
  // lights that turn on
  laptop.userData.light.intensity = laptop.visible ? 1.5 : 0;
  lamp.userData.light.intensity = lamp.visible ? 4 : 0;
  lights.userData.bulbs.forEach((b, i) => {
    const tw = 0.6 + 0.4 * Math.sin(t * 6 + i * 1.7);
    b.material.color.setRGB(1, 0.75 * tw + 0.2, 0.4 * tw);
  });

  // ----- paw -----
  if (activeDrop && activeDrop.p < 0.95) {
    const it = activeDrop.it;
    const target = it.parent.localToWorld(it.pos.clone());
    const st = pawStart(it);
    const pp = pawPath(activeDrop.p, target, st);
    pawRig.visible = true;
    pawRig.position.copy(pp);
    pawRig.lookAt(st);
  } else pawRig.visible = false;

  // ----- camera -----
  const c = (LAYOUT === 'h' ? CAMS_H : CAMS)[sc];
  const range = sc === 'A' ? SCENE_A : sc === 'B' ? SCENE_B : sc === 'C' ? SCENE_C : [40, 56];
  const u = (beat - range[0]) / (range[1] - range[0]);
  camera.position.set(c.pos[0] + 0.15 * Math.sin(t * 0.7), c.pos[1] + 0.05 * Math.sin(t * 0.9), c.pos[2] - c.push * u);
  camera.lookAt(...c.look);
  renderer.render(scene, camera);
};

function holdPoint(target, start) {
  const dir = start.clone().sub(target).setY(0).normalize();
  const side = start.y > 1;
  return target.clone().add(dir.multiplyScalar(side ? 0.62 : 0.3)).add(new THREE.Vector3(0, side ? 0.04 : 0.38, 0));
}
function pawStart(it) {
  if (LAYOUT === 'h') {
    if (it.set === 'C') return new THREE.Vector3(-3.6, 1.6, 1.8);
    // widescreen: the paw comes straight up from the bottom edge, like a thumb
    const tw = it.parent.localToWorld(it.pos.clone());
    const alt = Math.round(it.beat / 2) % 2 === 0 ? 0.7 : -0.7;
    return new THREE.Vector3(tw.x + alt, -2.4, 3.8);
  }
  if (it.set === 'C') return new THREE.Vector3(Math.round(it.beat / 2) % 2 === 0 ? 3.2 : -3.2, 1.6, 1.8);
  // alternate sides like a thumb flicking in from the bottom corners
  const right = Math.round(it.beat / 2) % 2 === 0;
  return new THREE.Vector3(right ? 3.0 : -3.0, -0.9, 2.8);
}

window.sceneReady = true;
