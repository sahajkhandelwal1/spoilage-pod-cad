import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const qs = new URLSearchParams(location.search);
const $ = (s) => document.querySelector(s);
const SHELL = new Set(['0.1', '5.1', '5.2', '5.3', '5.8', '5.9', '5.11', '5.12', '0.5']);
const DECOR = /^(silk|silk_dark|ink|label|ic_mark|trace_|air)/;

const state = {
  explode: +(qs.get('e') ?? 0),
  mode: qs.get('mode') ?? 'real',
  labels: qs.has('labels'),
  xray: qs.has('xray'),
  cut: qs.has('cut'),
  air: qs.has('air'),
  spin: false,
  dark: qs.has('dark'),
  isolate: null,
  selected: null,
  hovered: null,
};

// ------------------------------------------------------------------ renderer
const canvas = $('#gl');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;   // filmic curve keeps shading visible on white parts
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.localClippingEnabled = true;

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.03).texture;
scene.environmentIntensity = 0.36;

const camera = new THREE.PerspectiveCamera(22, 1, 5, 6000);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;

// three-point studio rig: shadow-casting key, soft fill, rim light from behind, plus sky/ground ambient
const key = new THREE.DirectionalLight(0xffffff, 2.9);
key.castShadow = true;
key.shadow.mapSize.set(4096, 4096);
key.shadow.bias = -0.0004;
key.shadow.normalBias = 0.35;
key.shadow.radius = 4.5;
scene.add(key, key.target);
const fill = new THREE.DirectionalLight(0xdfe8ff, 0.4);
fill.position.set(-300, 120, 200);
scene.add(fill);
const rim = new THREE.DirectionalLight(0xffffff, 0.9);
scene.add(rim, rim.target);
scene.add(new THREE.HemisphereLight(0xffffff, 0x9aa1a9, 0.32));

const ground = new THREE.Mesh(new THREE.CircleGeometry(900, 64), new THREE.ShadowMaterial({ opacity: 0.16 }));
ground.rotation.x = -Math.PI / 2;
ground.position.y = -1.15;
ground.receiveShadow = true;
scene.add(ground);

const cutPlane = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0);
const overlay = $('#overlay');
const octx = overlay.getContext('2d');

// ------------------------------------------------------------------ data
let man, cadRoot, meshes = [], insts = new Map(), byPid = new Map(), groupNodes = new Map(), groupZ = {};
const matLib = {}, tierLib = {}, hiCache = new Map();
let ghost, air = null, dirty = true, playing = null;

const col = (hex) => new THREE.Color(hex);

function buildMaterials() {
  for (const [name, m] of Object.entries(man.materials)) {
    const t = m.opacity < 1;
    const mat = new THREE.MeshPhysicalMaterial({
      color: col(m.color), metalness: m.metal, roughness: m.rough,
      transparent: t, opacity: m.opacity, depthWrite: !t, side: t ? THREE.DoubleSide : THREE.FrontSide,
      clearcoat: t ? 0.6 : 0, clearcoatRoughness: 0.15,
    });
    if (name === 'air' || name === 'led_glow' || name === 'uvc') { mat.emissive = col(m.color); mat.emissiveIntensity = 0.7; }
    if (name === 'diffuser') { mat.emissive = col('#2fe6a0'); mat.emissiveIntensity = 0.55; }
    if (name === 'epaper') { mat.emissive = col('#e9e7df'); mat.emissiveIntensity = 0.25; }
    mat.userData.src = m;
    matLib[name] = mat;
  }
  for (const [tier, t] of Object.entries(man.tiers)) {
    const base = col(t.color);
    const mk = (c, extra = {}) => new THREE.MeshPhysicalMaterial({ color: c, metalness: 0.05, roughness: 0.55, ...extra });
    tierLib[tier] = {
      base: mk(base),
      light: mk(base.clone().lerp(col('#ffffff'), 0.42), { metalness: 0.35, roughness: 0.35 }),
      dark: mk(base.clone().lerp(col('#000000'), 0.42)),
      clear: mk(base.clone().lerp(col('#ffffff'), 0.25), { transparent: true, opacity: 0.3, depthWrite: false, side: THREE.DoubleSide }),
    };
  }
  ghost = new THREE.MeshPhysicalMaterial({ color: col('#9aa3ad'), transparent: true, opacity: 0.07, depthWrite: false, roughness: 0.3, side: THREE.DoubleSide });
}

function tierVariant(src) {
  if (src.opacity < 1) return 'clear';
  if (src.metal >= 0.9) return 'light';
  const c = col(src.color);
  const lum = 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;
  return lum < 0.05 ? 'dark' : 'base';
}

function highlighted(mat) {
  if (!hiCache.has(mat)) {
    const h = mat.clone();
    h.emissive = col('#ff8a1f');
    h.emissiveIntensity = 0.55;
    if (h.transparent) h.opacity = Math.max(h.opacity, 0.55);
    hiCache.set(mat, h);
  }
  return hiCache.get(mat);
}

function applyMaterials() {
  const planes = state.cut ? [cutPlane] : [];
  for (const mesh of meshes) {
    const { mat, pid } = mesh.userData;
    const type = man.types[pid];
    let m;
    if (state.xray && SHELL.has(pid)) m = ghost;
    else if (state.mode === 'tier') m = tierLib[type.tier][tierVariant(man.materials[mat])];
    else m = matLib[mat];
    if (pid === state.selected || mesh.userData.uid === state.hovered) m = highlighted(m);
    m.clippingPlanes = planes;
    m.clipShadows = true;
    if (m.userData.side0 === undefined) m.userData.side0 = m.side;
    m.side = state.cut ? THREE.DoubleSide : m.userData.side0;
    mesh.material = m;
    mesh.castShadow = !(m.transparent && m.opacity < 0.5) && !DECOR.test(mat);
    mesh.receiveShadow = !m.transparent;
  }
  dirty = true;
}

// ------------------------------------------------------------------ explode
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

function offsetOf(inst, e = state.explode) {
  const f1 = smooth(0, 0.7, e), f2 = smooth(0.35, 1, e);
  return [inst.lift[0] * f2, inst.lift[1] * f2, inst.lift[2] * f2 + groupZ[inst.group] * f1];
}

function applyExplode() {
  for (const inst of insts.values()) {
    if (!inst.node) continue;
    const o = offsetOf(inst);
    inst.node.position.set(inst.base.x + o[0], inst.base.y + o[1], inst.base.z + o[2]);
  }
  if (air) air.group.visible = state.air && state.explode < 0.02;
  dirty = true;
}

const cadToWorld = (x, y, z) => new THREE.Vector3(x, z, -y);   // CAD is z-up, the scene is y-up (millimetres)

function bounds(filter = () => true) {
  const box = new THREE.Box3();
  for (const inst of insts.values()) {
    if (!filter(inst)) continue;
    const o = offsetOf(inst), c = inst.center, s = inst.size;
    box.expandByPoint(cadToWorld(c[0] + o[0] - s[0] / 2, c[1] + o[1] - s[1] / 2, c[2] + o[2] - s[2] / 2));
    box.expandByPoint(cadToWorld(c[0] + o[0] + s[0] / 2, c[1] + o[1] + s[1] / 2, c[2] + o[2] + s[2] / 2));
  }
  return box;
}

const hiddenPids = new Set();   // parts hidden for one story view; framing ignores them too
const visibleFilter = (inst) => (!state.isolate || inst.group === state.isolate) && !hiddenPids.has(inst.pid);

const VIEWS = { iso: [34, 17], front: [0, 6], top: [0, 89.5], under: [28, -38], hero: [30, 24], poster: [32, 13] };

function frame(view = 'iso', { aspect = camera.aspect, padX = 1.18, padY = 1.12, shift = 0 } = {}) {
  const [az, el] = VIEWS[view] ?? VIEWS.iso;
  const a = THREE.MathUtils.degToRad(az), e = THREE.MathUtils.degToRad(el);
  const dir = new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e));
  const box = bounds(visibleFilter);
  const c = box.getCenter(new THREE.Vector3());
  const up = Math.abs(el) > 85 ? new THREE.Vector3(0, 0, -1) : new THREE.Vector3(0, 1, 0);
  const right = new THREE.Vector3().crossVectors(up, dir).normalize();
  const upv = new THREE.Vector3().crossVectors(dir, right).normalize();
  let hw = 0, hh = 0, hd = 0;
  for (let i = 0; i < 8; i++) {
    const p = new THREE.Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).sub(c);
    hw = Math.max(hw, Math.abs(p.dot(right))); hh = Math.max(hh, Math.abs(p.dot(upv))); hd = Math.max(hd, Math.abs(p.dot(dir)));
  }
  const t = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
  const dist = Math.max((hh * padY) / t, (hw * padX) / (t * aspect)) + hd;
  camera.up.copy(up);
  c.addScaledVector(upv, -shift * 2 * (dist - hd) * t);
  camera.position.copy(c).addScaledVector(dir, dist);
  camera.near = Math.max(5, dist - hd * 3 - 300); camera.far = dist + hd * 3 + 1500;
  camera.updateProjectionMatrix();
  controls.target.copy(c);
  controls.update();
  // key light follows the framed volume
  const size = box.getSize(new THREE.Vector3());
  const r = Math.max(size.x, size.z) * 0.9 + 40;
  key.position.copy(c).add(new THREE.Vector3(r * 1.1, size.y * 0.5 + r * 1.6, r * 1.3));
  key.target.position.copy(c);
  rim.position.copy(c).add(new THREE.Vector3(-r * 1.3, size.y * 0.4 + r * 0.9, -r * 1.5));
  rim.target.position.copy(c);
  const sc = key.shadow.camera;
  const span = size.length() * 0.62 + 30;
  sc.left = -span; sc.right = span; sc.top = span; sc.bottom = -span; sc.near = 1; sc.far = span * 6 + 800;
  sc.updateProjectionMatrix();
  ground.position.y = box.min.y - 0.15;
  ground.scale.setScalar(state.explode > 0.12 && !state.isolate ? 0.085 : 1);
  dirty = true;
}

// ------------------------------------------------------------------ callouts
function labelSet() {
  const out = [];
  for (const uid of man.hero) {
    const inst = insts.get(uid);
    if (!inst || !visibleFilter(inst)) continue;
    const o = offsetOf(inst);
    const w = cadToWorld(inst.center[0] + o[0], inst.center[1] + o[1], inst.center[2] + o[2]);
    out.push({ inst, w, type: man.types[inst.pid] });
  }
  return out;
}

function drawCallouts(ctx, W, H, k = 1, opts = {}) {
  const ink = state.dark ? '#eceef0' : '#16181b', dim = state.dark ? '#9aa0a7' : '#5d636a';
  const items = labelSet().map((it) => {
    const p = it.w.clone().project(camera);
    return { ...it, x: (p.x * 0.5 + 0.5) * W, y: (-p.y * 0.5 + 0.5) * H };
  });
  if (!items.length) return;
  const cx = items.reduce((s, i) => s + i.x, 0) / items.length;
  const sides = { L: [], R: [] };
  for (const it of items) (it.x < cx ? sides.L : sides.R).push(it);
  // balance the two columns
  for (const [a, b, sgn] of [['L', 'R', 1], ['R', 'L', -1]]) {
    while (sides[a].length - sides[b].length > 2) {
      sides[a].sort((p, q) => sgn * (q.x - p.x));
      sides[b].push(sides[a].shift());
    }
  }
  const fs = 12.5 * k, lh = (opts.purpose ? 31 : 19) * k;
  const top = (opts.top ?? 70) * k, bottom = H - (opts.bottom ?? 90) * k;
  const colX = { L: (opts.margin ?? 250) * k, R: W - ((opts.margin ?? 250) + (opts.inward && (opts.margin ?? 0) > 100 ? 74 : 0)) * k };
  ctx.lineWidth = 1 * k;
  for (const side of ['L', 'R']) {
    const list = sides[side].sort((p, q) => p.y - q.y);
    // spread labels: merge overlapping neighbours into blocks centred on their anchors
    const blocks = [];
    for (const it of list) {
      blocks.push({ items: [it], pos: it.y });
      while (blocks.length > 1) {
        const p0 = blocks[blocks.length - 2], p1 = blocks[blocks.length - 1];
        if (p0.pos + p0.items.length * lh <= p1.pos) break;
        const items = p0.items.concat(p1.items);
        const pos = items.reduce((acc, x, i) => acc + x.y - i * lh, 0) / items.length;
        blocks.splice(blocks.length - 2, 2, { items, pos });
      }
    }
    for (const blk of blocks) blk.items.forEach((x, i) => { x.ly = blk.pos + i * lh; });
    let prev = top - lh;
    for (const it of list) { it.ly = Math.max(it.ly, prev + lh); prev = it.ly; }
    let next = bottom + lh;
    for (let i = list.length - 1; i >= 0; i--) { list[i].ly = Math.min(list[i].ly, next - lh); next = list[i].ly; }
    for (const it of list) {
      const lx = colX[side], dirn = side === 'L' ? 1 : -1;
      const tcol = man.tiers[it.type.tier].color;
      const ty = it.ly - (opts.purpose ? 6 * k : 0);
      const nameFont = `600 ${fs}px -apple-system, "Helvetica Neue", sans-serif`;
      const idFont = `${fs * 0.78}px ui-monospace, Menlo, monospace`;
      ctx.font = nameFont; const nw = ctx.measureText(it.type.name).width;
      ctx.font = idFont; const iw = ctx.measureText(it.inst.pid).width;
      // inward: text starts at the column and runs toward the model (live view, beside the panels)
      const lineEnd = opts.inward ? lx + dirn * (nw + iw + 14 * k) : lx;
      ctx.strokeStyle = dim; ctx.globalAlpha = 0.75; ctx.lineWidth = 1 * k;
      ctx.beginPath(); ctx.moveTo(it.x, it.y); ctx.lineTo(lineEnd + dirn * 26 * k, it.ly); ctx.lineTo(lineEnd + dirn * 6 * k, it.ly); ctx.stroke();
      ctx.globalAlpha = 1;
      ctx.fillStyle = tcol; ctx.beginPath(); ctx.arc(it.x, it.y, 3 * k, 0, 7); ctx.fill();
      ctx.strokeStyle = state.dark ? '#0e1013' : '#ffffff'; ctx.lineWidth = 1.2 * k; ctx.stroke();
      ctx.textBaseline = 'middle';
      const outward = side === 'L' ? 'right' : 'left', inwardAlign = side === 'L' ? 'left' : 'right';
      ctx.textAlign = opts.inward ? inwardAlign : outward;
      ctx.font = nameFont; ctx.fillStyle = ink;
      ctx.fillText(it.type.name, lx, ty);
      ctx.font = idFont; ctx.fillStyle = tcol;
      ctx.fillText(it.inst.pid, opts.inward ? lx + dirn * (nw + 8 * k) : lx - dirn * (nw + 8 * k), ty);
      if (opts.purpose) {
        ctx.textAlign = outward;
        ctx.fillStyle = dim; ctx.font = `${fs * 0.82}px -apple-system, "Helvetica Neue", sans-serif`;
        let str = it.type.purpose; const max = (opts.margin ?? 250) * k - 16 * k;
        while (ctx.measureText(str).width > max && str.length > 8) str = str.slice(0, -2);
        if (str !== it.type.purpose) str = str.trimEnd() + '\u2026';
        ctx.fillText(str, lx, it.ly + 9 * k);
      }
    }
  }
}

function drawTitleBlock(ctx, W, H, k, title, sub) {
  const ink = state.dark ? '#eceef0' : '#16181b', dim = state.dark ? '#9aa0a7' : '#5d636a';
  const x = 56 * k, y = H - 56 * k;
  ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = dim; ctx.font = `500 ${11 * k}px ui-monospace, Menlo, monospace`;
  ctx.fillText(`${title.toUpperCase()}  \u00b7  CONCEPT MODEL, NOT A FUNCTIONAL DESIGN  \u00b7  DIMENSIONS APPROXIMATE`, x, y - 58 * k);
  ctx.fillStyle = ink; ctx.font = `600 ${26 * k}px -apple-system, "Helvetica Neue", sans-serif`;
  ctx.fillText(man.name || 'Food-spoilage sensing pod', x, y - 26 * k);
  ctx.fillStyle = dim; ctx.font = `${12.5 * k}px ui-monospace, Menlo, monospace`;
  ctx.fillText(sub, x, y);
  // tier legend, stacked bottom right
  ctx.textAlign = 'right';
  Object.entries(man.tiers).reverse().forEach(([tier, t], i) => {
    const n = Object.values(man.types).filter((p) => p.tier === tier).length;
    const txt = `${t.label}  (${n})`;
    const yy = y - i * 24 * k;
    ctx.fillStyle = dim; ctx.font = `${13 * k}px -apple-system, "Helvetica Neue", sans-serif`;
    ctx.fillText(txt, W - 56 * k, yy);
    const w = ctx.measureText(txt).width;
    ctx.fillStyle = t.color; ctx.fillRect(W - 56 * k - w - 22 * k, yy - 11 * k, 12 * k, 12 * k);
  });
}

// ------------------------------------------------------------------ air path
function buildAir() {
  if (!man.air_path?.length) return;
  const pts = man.air_path.map((p) => new THREE.Vector3(p[0], p[1], p[2]));
  const curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal', 0.5);
  const group = new THREE.Group();
  const geo = new THREE.TubeGeometry(curve, 900, 0.55, 10);
  const line = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: '#0bbf7d' }));
  // faint always-on-top copy so the route reads even where parts hide it
  const through = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: '#0bbf7d', transparent: true, opacity: 0.22, depthTest: false }));
  through.renderOrder = 20;
  const n = 46;
  const dots = new THREE.InstancedMesh(new THREE.SphereGeometry(1.25, 14, 10), new THREE.MeshBasicMaterial({ color: '#eafff5', depthTest: false, transparent: true, opacity: 0.95 }), n);
  dots.frustumCulled = false; dots.renderOrder = 21;
  group.add(through);
  group.add(line, dots);
  cadRoot.add(group);
  air = { group, curve, dots, n };
}

function tickAir(t) {
  const m = new THREE.Matrix4();
  for (let i = 0; i < air.n; i++) {
    const u = (t * 0.045 + i / air.n) % 1;
    const p = air.curve.getPointAt(u);
    m.makeTranslation(p.x, p.y, p.z);
    air.dots.setMatrixAt(i, m);
  }
  air.dots.instanceMatrix.needsUpdate = true;
}

// ------------------------------------------------------------------ UI
function buildUI() {
  if (man.name) $('#podname').textContent = man.name;
  const nTypes = Object.keys(man.types).length;
  $('#stats').textContent = `${nTypes} part types · ${man.instances.length} placed parts · DIA ${man.envelope.diameter} × ${man.envelope.height} mm`;
  $('#legend').innerHTML = Object.entries(man.tiers).map(([k, t]) => {
    const n = Object.values(man.types).filter((p) => p.tier === k).length;
    return `<li><i style="background:${t.color}"></i><span>${t.label}</span><b>${n}</b></li>`;
  }).join('');
  $('#layers').innerHTML = man.groups.filter((g) => groupNodes.has(g.key)).reverse().map((g) => {
    const n = man.instances.filter((i) => i.group === g.key).length;
    return `<li data-g="${g.key}"><span>${g.title}</span><span>${n}</span></li>`;
  }).join('');
  $('#layers').onclick = (ev) => {
    const li = ev.target.closest('li'); if (!li) return;
    state.isolate = state.isolate === li.dataset.g ? null : li.dataset.g;
    syncUI(); applyVisibility(); frame('iso');
  };
  renderList('');
  $('#search').oninput = (ev) => renderList(ev.target.value.trim().toLowerCase());
  $('#partlist').onclick = (ev) => { const el = ev.target.closest('.part'); if (el) select(el.dataset.pid === state.selected ? null : el.dataset.pid); };
  $('#mode').onclick = (ev) => { const b = ev.target.closest('button'); if (!b) return; state.mode = b.dataset.v; syncUI(); applyMaterials(); };
  const bind = (id, k, fn) => { $(id).checked = state[k]; $(id).onchange = (ev) => { state[k] = ev.target.checked; fn?.(); dirty = true; }; };
  bind('#t-labels', 'labels');
  bind('#t-xray', 'xray', applyMaterials);
  bind('#t-cut', 'cut', applyMaterials);
  bind('#t-air', 'air', () => { if (state.air) { state.xray = true; $('#t-xray').checked = true; setExplode(0); applyMaterials(); } applyExplode(); });
  bind('#t-spin', 'spin', () => { controls.autoRotate = state.spin; });
  bind('#t-dark', 'dark', () => document.body.classList.toggle('dark', state.dark));
  document.body.classList.toggle('dark', state.dark);
  document.querySelectorAll('[data-cam]').forEach((b) => (b.onclick = () => frame(b.dataset.cam)));
  $('#explode').value = state.explode;
  $('#explode').oninput = (ev) => { playing = null; setExplode(+ev.target.value); };
  $('#play').onclick = () => { playing = { from: state.explode > 0.5 ? 1 : 0, t0: performance.now() }; };
  $('#shot').onclick = async () => { const blob = await still({ w: 3200, h: 2000, name: 'view' }); const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'pod-view.png'; a.click(); };
  syncUI();
}

function renderList(q) {
  const layers = [];
  for (const [pid, t] of Object.entries(man.types)) {
    if (q && !(`${pid} ${t.name} ${t.purpose} ${t.ref} ${t.tier}`.toLowerCase().includes(q))) continue;
    let L = layers.find((l) => l.name === t.layer);
    if (!L) layers.push((L = { name: t.layer, rows: [] }));
    L.rows.push(`<div class="part${pid === state.selected ? ' on' : ''}" data-pid="${pid}"><i style="background:${man.tiers[t.tier].color}"></i><code>${pid}</code><span>${t.name}</span><em>${t.qty > 1 ? '×' + t.qty : ''}</em></div>`);
  }
  $('#partlist').innerHTML = layers.map((l) => `<div class="grp">${l.name}</div>${l.rows.join('')}`).join('') || '<div class="grp">No parts match</div>';
}

function syncUI() {
  document.querySelectorAll('#mode button').forEach((b) => b.classList.toggle('on', b.dataset.v === state.mode));
  document.querySelectorAll('#layers li').forEach((li) => li.classList.toggle('on', li.dataset.g === state.isolate));
}

function applyVisibility() {
  for (const [k, node] of groupNodes) node.visible = !state.isolate || k === state.isolate;
  dirty = true;
}

function setExplode(v) { state.explode = v; $('#explode').value = v; applyExplode(); }

function select(pid) {
  state.selected = pid;
  const card = $('#card');
  if (!pid) card.hidden = true;
  else {
    const t = man.types[pid];
    card.hidden = false;
    card.innerHTML = `<div class="id">${pid} &middot; ${t.layer}</div><h3>${t.name}</h3>
      <p>${t.purpose}</p><p><span class="tier" style="background:${man.tiers[t.tier].color}">${t.tier}</span></p>
      <dl>${t.dims ? `<dt>Size</dt><dd>${t.dims} mm</dd>` : ''}${t.ref ? `<dt>Reference</dt><dd>${t.ref}</dd>` : ''}<dt>Quantity</dt><dd>${t.qty}</dd></dl>`;
  }
  renderList($('#search').value.trim().toLowerCase());
  applyMaterials();
}

// ------------------------------------------------------------------ picking
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
let moved = false, downAt = null;
function pick(ev) {
  mouse.set((ev.clientX / innerWidth) * 2 - 1, -(ev.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  for (const hit of ray.intersectObjects(meshes, false)) {
    const o = hit.object;
    if (!o.visible || !groupNodes.get(o.userData.group)?.visible) continue;
    if (state.xray && SHELL.has(o.userData.pid)) continue;
    if (state.cut && cutPlane.distanceToPoint(hit.point) < 0) continue;
    return o.userData;
  }
  return null;
}
canvas.addEventListener('pointerdown', (ev) => { downAt = [ev.clientX, ev.clientY]; });
canvas.addEventListener('pointermove', (ev) => {
  if (ev.buttons) { $('#tip').hidden = true; return; }
  const hit = pick(ev);
  const uid = hit?.uid ?? null;
  if (uid !== state.hovered) { state.hovered = uid; applyMaterials(); }
  const tip = $('#tip');
  if (hit) {
    const t = man.types[hit.pid];
    tip.hidden = false;
    tip.innerHTML = `${t.name}<small>${hit.pid} · ${t.tier}</small>`;
    tip.style.left = Math.min(ev.clientX + 14, innerWidth - 300) + 'px';
    tip.style.top = ev.clientY + 14 + 'px';
  } else tip.hidden = true;
});
canvas.addEventListener('pointerup', (ev) => {
  if (!downAt || Math.hypot(ev.clientX - downAt[0], ev.clientY - downAt[1]) > 4) return;
  const hit = pick(ev);
  select(hit ? hit.pid : null);
});

// ------------------------------------------------------------------ stills
async function still({ w, h, name, title, sub, callouts = false, purpose = false, bg = true }) {
  const prev = { size: renderer.getSize(new THREE.Vector2()), pr: renderer.getPixelRatio(), aspect: camera.aspect };
  renderer.setPixelRatio(1); renderer.setSize(w, h, false);
  camera.aspect = w / h; camera.updateProjectionMatrix();
  renderer.setClearColor(0x000000, 0);
  renderer.render(scene, camera);
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const ctx = c.getContext('2d');
  if (bg) {
    const g = ctx.createRadialGradient(w / 2, h * 0.45, 0, w / 2, h * 0.45, Math.max(w, h) * 0.75);
    if (state.dark) { g.addColorStop(0, '#1b1f25'); g.addColorStop(1, '#0b0c0f'); } else { g.addColorStop(0, '#ffffff'); g.addColorStop(1, '#e6e4dd'); }
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  }
  ctx.drawImage(renderer.domElement, 0, 0);
  const k = Math.min(w, h) / 1100;
  if (callouts) drawCallouts(ctx, w, h, k, { purpose, margin: purpose ? 335 : (w > h ? 420 : 300), top: 60, bottom: 150 });
  if (title) drawTitleBlock(ctx, w, h, k, title, sub);
  const blob = await new Promise((r) => c.toBlob(r, 'image/png'));
  renderer.setPixelRatio(prev.pr); renderer.setSize(prev.size.x, prev.size.y, false);
  camera.aspect = prev.aspect; camera.updateProjectionMatrix();
  dirty = true;
  return blob;
}

async function shoot(s) {
  state.mode = s.mode ?? 'real'; state.xray = !!s.xray; state.cut = !!s.cut; state.dark = !!s.dark;
  state.air = !!s.air; state.isolate = s.isolate ?? null; state.selected = s.select ?? null; state.hovered = null;
  const pad = s.pad ?? [1.3, 1.3];
  if (s.az !== undefined) VIEWS._tmp = [s.az, s.el ?? 10];
  setExplode(s.e ?? 0); applyVisibility(); applyMaterials();
  if (air) { air.group.visible = state.air; tickAir(3.1); }
  const w = s.w ?? 1600, h = s.h ?? 1200;
  camera.aspect = w / h;
  frame(s.az !== undefined ? '_tmp' : (s.view ?? 'iso'), { aspect: w / h, padX: pad[0], padY: pad[1], shift: s.shift ?? 0 });
  if (s.zoom) { camera.position.lerp(controls.target, 1 - 1 / s.zoom); }
  if (s.look) { const t = cadToWorld(...s.look); camera.position.add(t.clone().sub(controls.target)); controls.target.copy(t); }
  camera.lookAt(controls.target);
  await new Promise((r) => setTimeout(r, 60));
  const blob = await still({ ...s, w, h });
  await fetch(`/__save?name=${s.name}.png`, { method: 'POST', body: blob });
  return s.name;
}

async function renderAll() {
  document.body.classList.add('render');
  const nTypes = Object.keys(man.types).length;
  const sub = `${nTypes} part types  ·  ${man.instances.length} placed parts  ·  DIA ${man.envelope.diameter} × ${man.envelope.height} mm`;
  const name = man.name || 'Food-spoilage sensing pod';
  const shots = [
    { name: 'hero', w: 3200, h: 2400, e: 0, view: 'hero', title: 'Assembled', pad: [1.9, 1.75], shift: 0.03 },
    { name: 'hero-xray', w: 3200, h: 2400, e: 0, view: 'hero', xray: true, air: true, title: 'Internal layout and air path', pad: [1.9, 1.6], shift: 0.04 },
    { name: 'cutaway', w: 3200, h: 2400, e: 0, cut: true, title: 'Section view', pad: [1.7, 1.6], az: 58, el: 14, shift: 0.04 },
    { name: 'exploded', w: 2400, h: 4200, e: 1, view: 'poster', title: 'Exploded assembly', pad: [1.5, 1.13], shift: 0.04 },
    { name: 'exploded-callouts', w: 3300, h: 4200, e: 1, view: 'poster', callouts: true, purpose: true, title: 'Exploded assembly', pad: [1.9, 1.13], shift: 0.04 },
    { name: 'exploded-tiers', w: 3300, h: 4200, e: 1, view: 'poster', mode: 'tier', callouts: true, purpose: true, title: 'Sensing tiers', pad: [1.9, 1.13], shift: 0.04 },
    { name: 'exploded-dark', w: 2400, h: 4200, e: 1, view: 'poster', dark: true, title: 'Exploded assembly', pad: [1.5, 1.13], shift: 0.04 },
  ];
  for (const g of man.groups) {
    if (!groupNodes.has(g.key) || ['base', 'top', 'ring', 'frame', 'l0'].includes(g.key)) continue;
    shots.push({ name: `layer-${g.key}`, w: 3200, h: 2400, e: 1, az: 24, el: 30, isolate: g.key, callouts: true, title: g.title.replace(/\s+/g, ' '), pad: [2.4, 1.3], shift: 0.045 });
  }
  const only = qs.get('render');
  for (const s of shots) {
    if (only !== 'all' && !only.split(',').includes(s.name)) continue;
    await shoot({ ...s, sub });
    console.log('saved', s.name);
  }
  document.title = 'RENDER_DONE';
  $('#loading').style.display = 'grid';
  $('#loading').textContent = 'Stills saved to out/renders';
}

// ------------------------------------------------------------------ story background (9:16)
// Plain white sheet of real 3D renders, no text: the exploded assembly as the main image, with the
// assembled pod, a cutaway and two close-ups beside it. Open /?story with the dev server running.
async function renderStoryLight() {
  document.body.classList.add('render');
  const W = 1080, H = 1920, S = 3;
  const ink = document.createElement('canvas'); ink.width = W * S; ink.height = H * S;
  const ctx = ink.getContext('2d');
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, ink.width, ink.height);

  // Each view is drawn twice: the lit render, then an ambient-occlusion layer (soft contact shadows
  // in every gap and corner) multiplied on top so small parts separate from what they sit on.
  // Story-only colours, so the sheet reads as more colourful without changing the CAD palette.
  // byMat recolours a material everywhere; byPid recolours one material on one part type.
  const TINT = {
    byMat: {
      pcb_white: '#1b5a66',     // sensor board: deep teal instead of white
      acrylic: '#3fb9e6',       // manifold: brighter aqua
      tube: '#9eecd3',          // tubing: mint
      heatsink: '#d8472a',      // cold-trap heatsink: anodised red
      silicon: '#3f52cc',       // micro-GC chip: indigo
      nafion: '#f5a23a',        // dryer coil: amber
      glass: '#bfe6ff',         // cartridges: clearer blue glass
      clear: '#cfeeff',
    },
    byPid: {
      '3.11': { ec_white: '#f79a3e' },   // ammonia cell: orange
      '3.12': { ec_white: '#f2c63a' },   // hydrogen sulfide cell: yellow
      '3.14': { ec_white: '#4fc48b' },   // ethanol cell: green
      '3.15': { steel: '#d9a441' },      // CO2 sensor: gold
      '3.19': { steel: '#1fa79b' },      // trimethylamine can: teal
      '3.16': { steel: '#e58bb5' },      // oxygen sensor: rose
      '3.9': { steel: '#e9c46a' },       // metal-oxide array: pale gold
      '3.30': { ic_black: '#7a4fd6' },   // flow sensor: violet
      '3.7': { tin: '#8fb8ff' },         // blower: steel blue
    },
  };
  const tintCache = new Map();
  const tinted = (mesh) => {
    const { pid, mat } = mesh.userData;
    const hex = TINT.byPid[pid]?.[mat] ?? TINT.byMat[mat];
    if (!hex || !matLib[mat]) return null;
    const k = `${mat}|${hex}`;
    if (!tintCache.has(k)) {
      const m = matLib[mat].clone(); m.color = col(hex);
      // tinted metals read as dark mirrors; soften them so the colour itself shows
      if (TINT.byPid[pid]?.[mat] && m.metalness > 0.4) { m.metalness = 0.3; m.roughness = 0.42; }
      tintCache.set(k, m);
    }
    const m = tintCache.get(k);
    m.side = state.cut ? THREE.DoubleSide : matLib[mat].userData.side0 ?? matLib[mat].side;
    return m;
  };

  const snap = (v) => {
    Object.assign(state, { mode: 'real', xray: false, cut: !!v.cut, air: false, isolate: v.isolate ?? null, dark: false, selected: null, hovered: null });
    hiddenPids.clear(); (v.hide ?? []).forEach((pid) => hiddenPids.add(pid));
    setExplode(v.e ?? 0); applyVisibility(); applyMaterials();
    for (const mesh of meshes) { const m = tinted(mesh); if (m) mesh.material = m; }
    if (air) air.group.visible = false;
    const hidden = (v.hide ?? []).flatMap((pid) => byPid.get(pid) ?? []).filter((i) => i.node);
    hidden.forEach((i) => { i.node.visible = false; });
    const w = Math.round(v.w * S), h = Math.round(v.h * S);
    const tile = document.createElement('canvas'); tile.width = w; tile.height = h;
    const tctx = tile.getContext('2d');
    tctx.fillStyle = '#ffffff'; tctx.fillRect(0, 0, w, h);
    renderer.setPixelRatio(1); renderer.setSize(w, h, false);
    camera.aspect = w / h;
    VIEWS._s = [v.az, v.el];
    frame('_s', { aspect: w / h, padX: v.pad ?? 1.1, padY: v.pad ?? 1.1, shift: v.shift ?? 0 });
    ground.material.opacity = v.shadow ?? 0.2;
    renderer.clippingPlanes = v.cut ? [cutPlane] : [];        // also clips the occlusion pass

    // 1. lit render, on transparency
    renderer.setClearColor(0x000000, 0);
    renderer.render(scene, camera);
    tctx.drawImage(renderer.domElement, 0, 0);
    // tight bounds of the object itself (the soft ground shadow is too faint to count)
    const probe = document.createElement('canvas'); probe.width = v.w; probe.height = v.h;
    const pctx = probe.getContext('2d', { willReadFrequently: true });
    pctx.drawImage(renderer.domElement, 0, 0, v.w, v.h);
    const data = pctx.getImageData(0, 0, v.w, v.h).data;
    let x0 = v.w, y0 = v.h, x1 = 0, y1 = 0;
    for (let py = 0; py < v.h; py++) for (let px = 0; px < v.w; px++) {
      if (data[(py * v.w + px) * 4 + 3] > 62) { if (px < x0) x0 = px; if (px > x1) x1 = px; if (py < y0) y0 = py; if (py > y1) y1 = py; }
    }
    if (x0 <= 1 || y0 <= 1 || x1 >= v.w - 2 || y1 >= v.h - 2) console.warn('story view touches its tile edge', v.name);

    // 2. ambient occlusion only (white = open, grey = occluded)
    const composer = new EffectComposer(renderer);
    composer.setPixelRatio(1); composer.setSize(w, h);
    composer.addPass(new RenderPass(scene, camera));
    const ao = new GTAOPass(scene, camera, w, h);
    ao.output = GTAOPass.OUTPUT.Denoise;
    ao.updateGtaoMaterial({ radius: v.aoRadius ?? 5, distanceExponent: 1.2, thickness: 1.2, distanceFallOff: 1, scale: 1.25, samples: 16 });
    ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 5, rings: 2, samples: 16 });
    // glass, tubing and the shadow catcher must not occlude what is seen through them
    const baseHide = ao.overrideVisibility.bind(ao), baseShow = ao.restoreVisibility.bind(ao);
    let ghosts = [];
    ao.overrideVisibility = () => {
      baseHide();
      ghosts = meshes.filter((m) => m.visible && (m.material.transparent || DECOR.test(m.userData.mat)));
      ghosts.forEach((m) => { m.visible = false; });
      ground.visible = false;
    };
    ao.restoreVisibility = () => { baseShow(); ghosts.forEach((m) => { m.visible = true; }); ground.visible = true; };
    composer.addPass(ao);
    composer.render();
    tctx.globalCompositeOperation = 'multiply'; tctx.globalAlpha = v.aoMix ?? 0.9;
    tctx.drawImage(renderer.domElement, 0, 0);

    composer.dispose(); ao.dispose?.();
    renderer.clippingPlanes = [];
    hidden.forEach((i) => { i.node.visible = true; });
    hiddenPids.clear();
    return { tile, box: { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 } };
  };

  // Render each view into its own tile (sizes in 1080 x 1920 units), then place every object by its
  // measured bounds so the columns share exact edges, centre lines and gaps.
  const hideCover = ['M.3', '3.33', '3.34', '4.2', '4.5', '4.10', '3.22'];
  const T = {
    exploded: snap({ name: 'exploded', w: 640, h: 1500, az: 33, el: 15, e: 1, pad: 0.92, shadow: 0.16, aoRadius: 7 }),
    hero: snap({ name: 'hero', w: 560, h: 500, az: 30, el: 22, pad: 0.92 }),
    cut: snap({ name: 'cut', w: 560, h: 460, az: 58, el: 14, cut: true, pad: 0.9, shadow: 0.1 }),
    sense: snap({ name: 'sense', w: 560, h: 420, az: 26, el: 36, isolate: 'l3b', hide: hideCover, pad: 0.9 }),
    air: snap({ name: 'air', w: 560, h: 420, az: 24, el: 34, isolate: 'l3a', hide: ['M.3'], pad: 0.9 }),
  };

  // Instagram's own UI covers about the top 230 and bottom 250 px, so content lives between these
  const top = 256, bottom = 1660, band = bottom - top;
  const stack = [['hero', 392], ['cut', 304], ['sense', 374], ['air', 374]];   // target object widths
  const minGap = 40;
  let hs = stack.map(([k, wd]) => (wd * T[k].box.h) / T[k].box.w);
  let sum = hs.reduce((p, q) => p + q, 0);
  if (sum + 3 * minGap > band) {                       // shrink the column evenly if it would overflow
    const kf = (band - 3 * minGap) / sum;
    stack.forEach((c) => { c[1] *= kf; }); hs = hs.map((v) => v * kf); sum *= kf;
  }
  const gap = (band - sum) / 3;
  const exF = band / T.exploded.box.h, exW = T.exploded.box.w * exF;
  const colW = Math.max(...stack.map((c) => c[1]));
  const margin = (W - colW - exW) / 3;                 // equal left, middle and right spacing
  const axis = margin + colW / 2;

  ctx.imageSmoothingQuality = 'high';
  const place = (t, f, ox, oy) => {                    // put the object's top-left corner at (ox, oy)
    ctx.globalCompositeOperation = 'multiply';
    ctx.drawImage(t.tile, (ox - t.box.x * f) * S, (oy - t.box.y * f) * S, (t.tile.width / S) * f * S, (t.tile.height / S) * f * S);
    ctx.globalCompositeOperation = 'source-over';
  };
  place(T.exploded, exF, margin + colW + margin, top);
  let yy = top;
  stack.forEach(([k, wd], i) => {
    const f = wd / T[k].box.w;
    place(T[k], f, axis - wd / 2, yy);
    yy += hs[i] + gap;
  });

  function compose(scale) {
    const c = document.createElement('canvas'); c.width = W * scale; c.height = H * scale;
    const g = c.getContext('2d');
    g.fillStyle = '#ffffff'; g.fillRect(0, 0, c.width, c.height);
    g.imageSmoothingQuality = 'high';
    g.drawImage(ink, 0, 0, c.width, c.height);
    return c;
  }
  const save = async (canvas, name) => {
    const blob = await new Promise((r) => canvas.toBlob(r, 'image/png'));
    await fetch(`/__save?name=${name}.png`, { method: 'POST', body: blob });
  };
  await save(compose(1), 'story-white');
  await save(compose(2), 'story-white-2x');
  document.title = 'STORY_DONE';
  $('#loading').style.display = 'grid'; $('#loading').textContent = 'Story background saved to out/renders';
}

// ------------------------------------------------------------------ boot
function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h; camera.updateProjectionMatrix();
  const pr = Math.min(devicePixelRatio, 2);
  overlay.width = w * pr; overlay.height = h * pr;
  dirty = true;
}
addEventListener('resize', resize);
controls.addEventListener('change', () => { dirty = true; });

function loop(t) {
  requestAnimationFrame(loop);
  if (playing) {
    const u = Math.min(1, (t - playing.t0) / 3800);
    const eased = u * u * (3 - 2 * u);
    setExplode(playing.from ? 1 - eased : eased);
    if (u >= 1) playing = null;
  }
  controls.update();
  const live = state.spin || (air && air.group.visible);
  if (air && air.group.visible) tickAir(t / 1000);
  if (!dirty && !live) return;
  dirty = false;
  renderer.setClearColor(0x000000, 0);
  renderer.render(scene, camera);
  octx.clearRect(0, 0, overlay.width, overlay.height);
  if (state.labels) {
    const wide = innerWidth > 900;
    drawCallouts(octx, overlay.width, overlay.height, overlay.width / innerWidth, { inward: true, margin: wide ? 254 : 16, top: 96, bottom: 96 });
  }
}

async function boot() {
  const [m, gltf] = await Promise.all([
    fetch('/parts.json').then((r) => r.json()),
    new GLTFLoader().loadAsync('/pod.glb'),
  ]);
  man = m;
  for (const g of man.groups) groupZ[g.key] = g.z;
  buildMaterials();
  gltf.scene.scale.setScalar(1000);
  scene.add(gltf.scene);
  cadRoot = gltf.scene.getObjectByName('pod') ?? gltf.scene.children[0];
  const nodeByName = new Map();
  gltf.scene.traverse((o) => { if (o.name) nodeByName.set(o.name, o); });
  for (const g of man.groups) { const n = nodeByName.get(`G_${g.key}`); if (n) groupNodes.set(g.key, n); }
  for (const i of man.instances) {
    const node = nodeByName.get(i.uid);
    const inst = { ...i, node, base: node ? node.position.clone() : null };
    insts.set(i.uid, inst);
    if (!byPid.has(i.pid)) byPid.set(i.pid, []);
    byPid.get(i.pid).push(inst);
  }
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    let mat = null, uid = null;
    for (let p = o; p; p = p.parent) {
      const nm = p.userData?.name ?? p.name ?? '';
      if (!mat && nm.includes('|')) { [uid, mat] = nm.split('|'); if (!man.materials[mat]) mat = mat.replace(/_\d+$/, ''); }
      if (!uid && insts.has(nm)) uid = nm;
    }
    if (!uid || !insts.has(uid) || !man.materials[mat]) { o.visible = false; console.warn('unmapped mesh', o.name); return; }
    const inst = insts.get(uid);
    o.userData = { uid, mat, pid: inst.pid, group: inst.group };
    meshes.push(o);
  });
  buildAir();
  resize();
  buildUI();
  applyMaterials(); applyExplode(); applyVisibility();
  frame(qs.get('view') ?? 'iso');
  $('#loading').style.display = 'none';
  window.pod = { state, frame, setExplode, select, man, insts, applyMaterials, still, shoot, get air() { return air; }, scene, camera };
  requestAnimationFrame(loop);
  if (qs.get('story') === 'blueprint') {
    const { renderStory } = await import('./story.js');
    await renderStory({ renderer, scene, meshes, man, state, bounds, setExplode, applyVisibility, ground, cutPlane, DECOR,
      get air() { return air; } });
    return;
  }
  if (qs.has('story')) { await renderStoryLight(); return; }
  if (qs.has('render')) renderAll();
}
boot().catch((e) => { $('#loading').textContent = 'Failed to load model: ' + e.message; console.error(e); });
