// Blueprint sheet for a 9:16 story background: line drawings of the pod (exploded, elevation,
// section, per-layer plans) on blueprint blue. Open the dev server at /?story to render it.
import * as THREE from 'three';

const W = 1080, H = 1920, S = 3;   // output size and internal supersampling
const C = {
  bg0: '#0e3560', bg1: '#071c36', line: '#eef7ff', shade: '#86c2ff', accent: '#7fe3bd',
  text: 'rgba(238,247,255,0.92)', dim: 'rgba(238,247,255,0.58)', faint: 'rgba(238,247,255,0.22)',
};
const MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace';
const SANS = '-apple-system, "Helvetica Neue", "Segoe UI", sans-serif';
const GROUP_LABEL = {
  top: 'TOP SHELL', l5: 'L5 INTERFACE', ring: 'INTAKE RING', l4: 'L4 OPTICS', l3b: 'L3B GAS SENSING',
  l3a: 'L3A PNEUMATICS', l2: 'L2 LOGIC + AI', l1: 'L1 POWER', frame: 'MID-FRAME', l0: 'L0 CHARGING', base: 'BASE SHELL',
};

const EDGE_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tN; uniform sampler2D tI; uniform sampler2D tD;
uniform vec2 px; uniform float th; uniform float dth; uniform float lineA; uniform float shadeA;
uniform vec3 lineCol; uniform vec3 shadeCol;
void main() {
  vec4 n0 = texture2D(tN, vUv); vec3 i0 = texture2D(tI, vUv).rgb; float d0 = texture2D(tD, vUv).r;
  float e = 0.0; float sil = 0.0; float dsum = 0.0;
  for (int k = 0; k < 4; k++) {
    vec2 o = k == 0 ? vec2(1.0, 0.0) : k == 1 ? vec2(-1.0, 0.0) : k == 2 ? vec2(0.0, 1.0) : vec2(0.0, -1.0);
    vec2 u = vUv + o * px * th;
    vec4 n1 = texture2D(tN, u); vec3 i1 = texture2D(tI, u).rgb;
    e = max(e, step(0.3, distance(n0.rgb, n1.rgb)) * min(n0.a, n1.a));   // crease
    e = max(e, step(0.01, distance(i0, i1)));                             // part boundary
    dsum += texture2D(tD, u).r;
    sil = max(sil, abs(n0.a - texture2D(tN, vUv + o * px * th * 2.1).a));  // heavier outer outline
  }
  e = max(e, step(dth, abs(dsum - 4.0 * d0)) * n0.a);                     // depth step
  e = max(e, sil);
  vec3 nv = normalize(n0.rgb * 2.0 - 1.0);
  float sh = n0.a * (0.3 + 0.7 * max(dot(nv, normalize(vec3(-0.45, 0.55, 0.7))), 0.0)) * shadeA;
  float la = e * lineA;
  float a = la + sh * (1.0 - la);
  vec3 col = (lineCol * la + shadeCol * sh * (1.0 - la)) / max(a, 1e-4);
  gl_FragColor = vec4(col * a, a);
}`;

export async function renderStory(api) {
  const { renderer, scene, meshes, man, state } = api;
  document.body.classList.add('render');
  api.ground.visible = false;
  if (api.air) api.air.group.visible = false;
  renderer.setPixelRatio(1);

  // ---- classify meshes and give each an id colour
  const normalMat = new THREE.MeshNormalMaterial({ side: THREE.DoubleSide });
  meshes.forEach((m, i) => {
    const src = man.materials[m.userData.mat];
    const decor = api.DECOR.test(m.userData.mat) && m.userData.mat !== 'ink';
    m.userData.bp = decor ? 'skip' : src.opacity < 1 ? 'glass' : 'solid';
    const c = new THREE.Color().setHSL((i * 0.61803) % 1, 0.85, 0.3 + 0.4 * ((i * 7) % 11) / 11);
    m.userData.idMat = new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide });
  });

  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 4000);
  const quadScene = new THREE.Scene();
  const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const U = {
    tN: { value: null }, tI: { value: null }, tD: { value: null }, px: { value: new THREE.Vector2() },
    th: { value: 1.6 }, dth: { value: 1e-4 }, lineA: { value: 1 }, shadeA: { value: 0.1 },
    lineCol: { value: new THREE.Color(C.line) }, shadeCol: { value: new THREE.Color(C.shade) },
  };
  quadScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    uniforms: U, fragmentShader: EDGE_FRAG, transparent: true, depthTest: false,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
  })));

  function frameOrtho(az, el, rw, rh, pad) {
    const a = THREE.MathUtils.degToRad(az), e = THREE.MathUtils.degToRad(el);
    const dir = new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e));
    const box = api.bounds((inst) => !state.isolate || inst.group === state.isolate);
    const c = box.getCenter(new THREE.Vector3());
    const up = Math.abs(el) > 85 ? new THREE.Vector3(0, 0, -1) : new THREE.Vector3(0, 1, 0);
    const right = new THREE.Vector3().crossVectors(up, dir).normalize();
    const upv = new THREE.Vector3().crossVectors(dir, right).normalize();
    let hw = 0, hh = 0, hd = 0;
    for (let i = 0; i < 8; i++) {
      const p = new THREE.Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).sub(c);
      hw = Math.max(hw, Math.abs(p.dot(right))); hh = Math.max(hh, Math.abs(p.dot(upv))); hd = Math.max(hd, Math.abs(p.dot(dir)));
    }
    const half = Math.max(hh * pad, (hw * pad * rh) / rw);
    cam.top = half; cam.bottom = -half; cam.right = (half * rw) / rh; cam.left = -cam.right;
    cam.near = 1; cam.far = 2 * hd + 400;
    cam.up.copy(up);
    cam.position.copy(c).addScaledVector(dir, hd + 200);
    cam.lookAt(c);
    cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    return { ppm: rh / (2 * half), hw, hh };
  }

  let rtN = null, rtI = null;
  function targets(w, h) {
    rtN?.dispose(); rtI?.dispose();
    rtN = new THREE.WebGLRenderTarget(w, h, { depthTexture: new THREE.DepthTexture(w, h) });
    rtI = new THREE.WebGLRenderTarget(w, h);
  }

  function linePass(kind, w, h, planes, lineA, shadeA) {
    normalMat.clippingPlanes = planes;
    for (const m of meshes) { m.visible = m.userData.bp === kind; m.userData.idMat.clippingPlanes = planes; }
    renderer.setClearColor(0x000000, 0);
    for (const m of meshes) m.material = normalMat;
    renderer.setRenderTarget(rtN); renderer.clear(); renderer.render(scene, cam);
    for (const m of meshes) m.material = m.userData.idMat;
    renderer.setRenderTarget(rtI); renderer.clear(); renderer.render(scene, cam);
    renderer.setRenderTarget(null);
    U.tN.value = rtN.texture; U.tI.value = rtI.texture; U.tD.value = rtN.depthTexture;
    U.px.value.set(1 / w, 1 / h); U.dth.value = 0.3 / (cam.far - cam.near);
    U.lineA.value = lineA; U.shadeA.value = shadeA;
    renderer.clear(); renderer.render(quadScene, quadCam);
  }

  // ---- the ink layer: every drawing and annotation, on transparency
  const ink = document.createElement('canvas'); ink.width = W * S; ink.height = H * S;
  const ctx = ink.getContext('2d');
  ctx.imageSmoothingQuality = 'high';

  function drawView(v) {
    state.isolate = v.isolate ?? null;
    api.setExplode(v.e ?? 0); api.applyVisibility();
    const w = Math.round(v.w * S), h = Math.round(v.h * S);
    renderer.setSize(w, h, false);
    targets(w, h);
    const f = frameOrtho(v.az, v.el, v.w, v.h, v.pad ?? 1.12);
    const planes = v.cut ? [api.cutPlane] : [];
    linePass('solid', w, h, planes, 1, v.shade ?? 0.11);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.drawImage(renderer.domElement, Math.round(v.x * S), Math.round(v.y * S));
    linePass('glass', w, h, planes, 1, 0);
    ctx.globalAlpha = v.glass ?? 0.38;
    ctx.drawImage(renderer.domElement, Math.round(v.x * S), Math.round(v.y * S));
    ctx.globalAlpha = 1;
    v.ppm = f.ppm; v.hwPx = f.hw * f.ppm; v.hhPx = f.hh * f.ppm;
    v.project = (world) => { const p = world.clone().project(cam); return [v.x + (p.x * 0.5 + 0.5) * v.w, v.y + (-p.y * 0.5 + 0.5) * v.h]; };
    return v;
  }

  // ---- layout (in 1080 x 1920 units). Story UI covers roughly the top 250 and bottom 250 px.
  const L = { x0: 52, x1: 1028, colW: 404, exX: 500 };
  const y0 = 310;
  const views = {
    exploded: { x: L.exX, y: y0 - 16, w: L.x1 - L.exX, h: 1212, az: 34, el: 19, e: 1, pad: 1.02, shade: 0.12 },
    front: { x: L.x0, y: y0, w: L.colW, h: 214, az: 0, el: 0, pad: 1.22, n: '01', title: 'FRONT ELEVATION' },
    section: { x: L.x0, y: y0 + 254, w: L.colW, h: 214, az: 90, el: 0, cut: true, pad: 1.22, n: '02', title: 'SECTION A-A' },
  };
  const cell = 184, gap = 36, ry = y0 + 510;
  const rows = [
    [['top', null, '03', 'TOP'], ['l4', 'l4', '04', 'OPTICAL DECK']],
    [['l3b', 'l3b', '05', 'GAS SENSING DECK'], ['l3a', 'l3a', '06', 'PNEUMATICS DECK']],
    [['l2', 'l2', '07', 'LOGIC + AI BOARD'], ['l1', 'l1', '08', 'POWER']],
  ];
  rows.forEach((row, r) => row.forEach(([key, isolate, n, title], c) => {
    views[key] = { x: L.x0 + c * (cell + gap), y: ry + r * (cell + 44), w: cell, h: cell, az: 0, el: 90, isolate, pad: 1.08, n, title };
  }));

  // exploded view first, and remember where each layer landed for its label
  const ex = drawView(views.exploded);
  const anchors = [];
  for (const g of man.groups) {
    const box = api.bounds((inst) => inst.group === g.key);
    if (box.isEmpty()) continue;
    const c = box.getCenter(new THREE.Vector3());
    anchors.push({ key: g.key, p: ex.project(c) });
  }
  for (const k of Object.keys(views)) if (k !== 'exploded') drawView(views[k]);

  // ---- annotations
  ctx.setTransform(S, 0, 0, S, 0, 0);
  const line = (x1, y1, x2, y2, col = C.dim, w = 1, dash = []) => { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.setLineDash(dash); ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); ctx.setLineDash([]); };
  const text = (s, x, y, { size = 10, col = C.dim, align = 'left', font = MONO, weight = 500, spacing = 1.2 } = {}) => {
    ctx.font = `${weight} ${size}px ${font}`; ctx.fillStyle = col; ctx.textAlign = align; ctx.textBaseline = 'alphabetic';
    try { ctx.letterSpacing = `${spacing}px`; } catch (e) { /* older browsers */ }
    ctx.fillText(s, x, y);
  };
  const arrow = (x, y, dx, dy) => { ctx.fillStyle = C.dim; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - dx * 6 - dy * 2.2, y - dy * 6 + dx * 2.2); ctx.lineTo(x - dx * 6 + dy * 2.2, y - dy * 6 - dx * 2.2); ctx.fill(); };

  // sheet border, corner marks and header
  const B = { x: 30, y: 232, w: W - 60, h: 1436 };
  ctx.strokeStyle = C.faint; ctx.lineWidth = 1; ctx.strokeRect(B.x, B.y, B.w, B.h);
  ctx.strokeRect(B.x + 6, B.y + 6, B.w - 12, B.h - 12);
  for (let i = 1; i < 8; i++) { const yy = B.y + (B.h * i) / 8; line(B.x, yy, B.x + 6, yy, C.dim); line(B.x + B.w - 6, yy, B.x + B.w, yy, C.dim); }
  for (let i = 1; i < 4; i++) { const xx = B.x + (B.w * i) / 4; line(xx, B.y, xx, B.y + 6, C.dim); line(xx, B.y + B.h - 6, xx, B.y + B.h, C.dim); }
  text('DWG  FSP-001', L.x0, 270, { size: 12, col: C.text });
  text('EXPLODED ASSEMBLY + PROFILES', L.x0 + 134, 270, { size: 12 });
  text('SHEET 1 / 1   NOT TO SCALE', L.x1, 270, { size: 12, align: 'right' });
  line(L.x0, 283, L.x1, 283, C.faint);

  // captions and centre lines for the small views
  for (const [k, v] of Object.entries(views)) {
    if (k === 'exploded') continue;
    const cx = v.x + v.w / 2, cy = v.y + v.h / 2;
    line(cx, v.y + 2, cx, v.y + v.h - 2, C.faint, 0.8, [9, 3, 2, 3]);
    if (v.el > 80) line(v.x + 2, cy, v.x + v.w - 2, cy, C.faint, 0.8, [9, 3, 2, 3]);
    const ty = v.y + v.h + 20;
    text(v.n, v.x, ty, { size: 12, col: C.accent, weight: 700 });
    text(v.title, v.x + 28, ty, { size: 12, col: C.text });
    line(v.x, ty + 7, v.x + v.w, ty + 7, C.faint);
  }

  // dimensions on the front elevation
  {
    const v = views.front, cx = v.x + v.w / 2, cy = v.y + v.h / 2;
    const hw = 52 * v.ppm, hh = v.hhPx;
    const yd = cy + hh + 13;
    line(cx - hw, yd, cx + hw, yd); arrow(cx - hw, yd, -1, 0); arrow(cx + hw, yd, 1, 0);
    line(cx - hw, yd - 9, cx - hw, yd + 4, C.faint); line(cx + hw, yd - 9, cx + hw, yd + 4, C.faint);
    ctx.clearRect(cx - 28, yd - 8, 56, 16);
    text('Ø104', cx, yd + 4, { size: 11, align: 'center', col: C.text });
    const xd = cx + hw + 20;
    line(xd, cy - hh, xd, cy + hh); arrow(xd, cy - hh, 0, -1); arrow(xd, cy + hh, 0, 1);
    line(xd - 4, cy - hh, xd + 9, cy - hh, C.faint); line(xd - 4, cy + hh, xd + 9, cy + hh, C.faint);
    ctx.clearRect(xd - 8, cy - 9, 16, 18);
    ctx.save(); ctx.translate(xd + 3.5, cy); ctx.rotate(-Math.PI / 2); text('77', 0, 0, { size: 11, align: 'center', col: C.text }); ctx.restore();
    // section marker
    line(cx, v.y - 2, cx, v.y + 9, C.accent, 1.2); text('A', cx + 6, v.y + 9, { size: 11, col: C.accent, weight: 700 });
  }

  // layer labels down the exploded view
  anchors.sort((p, q) => p.p[1] - q.p[1]);
  let prev = -1e9;
  for (const an of anchors) {
    const y = Math.max(an.p[1], prev + 19); prev = y;
    const lx = L.exX - 4;
    text(GROUP_LABEL[an.key] ?? an.key, lx, y + 4, { size: 11.5, col: C.text, spacing: 0.9 });
    ctx.font = `500 11.5px ${MONO}`; try { ctx.letterSpacing = '0.9px'; } catch (e) { /* older browsers */ }
    const tw = ctx.measureText(GROUP_LABEL[an.key] ?? an.key).width + 8;
    const tx = Math.max(an.p[0] - Math.min(ex.hwPx * 0.62, 118), lx + tw + 18);
    line(lx + tw, y, tx - 10, y, C.faint); line(tx - 10, y, tx, an.p[1], C.faint);
    ctx.fillStyle = C.accent; ctx.beginPath(); ctx.arc(tx, an.p[1], 2.1, 0, 7); ctx.fill();
  }

  // title block
  {
    const tb = { x: L.x0, y: 1524, w: L.x1 - L.x0, h: 124 };
    ctx.strokeStyle = C.dim; ctx.lineWidth = 1; ctx.strokeRect(tb.x, tb.y, tb.w, tb.h);
    const split = tb.x + 590;
    line(split, tb.y, split, tb.y + tb.h, C.dim);
    text('TITLE', tb.x + 14, tb.y + 22, { size: 10 });
    text((man.name || 'Food-spoilage sensing pod').toUpperCase(), tb.x + 14, tb.y + 58, { size: 30, col: C.text, font: SANS, weight: 700, spacing: 0.4 });
    text('A reusable pod that measures whether food is still good,', tb.x + 14, tb.y + 84, { size: 15.5, font: SANS, weight: 400, spacing: 0.1, col: C.text });
    text('instead of trusting the printed date.', tb.x + 14, tb.y + 105, { size: 15.5, font: SANS, weight: 400, spacing: 0.1, col: C.text });
    const cells = [['PART TYPES', String(Object.keys(man.types).length)], ['PLACED PARTS', String(man.instances.length)],
      ['ENVELOPE', `Ø${man.envelope.diameter} × ${man.envelope.height} mm`], ['STATUS', 'CONCEPT MODEL']];
    const cw = (tb.x + tb.w - split) / 2, ch = tb.h / 2;
    cells.forEach(([k, val], i) => {
      const x = split + (i % 2) * cw, y = tb.y + Math.floor(i / 2) * ch;
      if (i % 2) line(x, tb.y, x, tb.y + tb.h, C.faint);
      if (i >= 2) line(split, y, tb.x + tb.w, y, C.faint);
      text(k, x + 12, y + 22, { size: 10 });
      text(val, x + 12, y + 46, { size: 15.5, col: i === 3 ? C.accent : C.text, weight: 600, spacing: 0.5 });
    });
  }

  // ---- compose over the blueprint background and save
  function compose(scale, alpha) {
    const c = document.createElement('canvas'); c.width = W * scale; c.height = H * scale;
    const g = c.getContext('2d');
    g.scale(scale, scale);
    const grad = g.createRadialGradient(W * 0.6, H * 0.42, 60, W * 0.6, H * 0.42, H * 0.78);
    grad.addColorStop(0, C.bg0); grad.addColorStop(1, C.bg1);
    g.fillStyle = grad; g.fillRect(0, 0, W, H);
    for (let x = 0; x <= W; x += 20) { g.strokeStyle = x % 100 === 0 ? 'rgba(170,210,255,0.085)' : 'rgba(170,210,255,0.04)'; g.lineWidth = 1; g.beginPath(); g.moveTo(x + 0.5, 0); g.lineTo(x + 0.5, H); g.stroke(); }
    for (let y = 0; y <= H; y += 20) { g.strokeStyle = y % 100 === 0 ? 'rgba(170,210,255,0.085)' : 'rgba(170,210,255,0.04)'; g.lineWidth = 1; g.beginPath(); g.moveTo(0, y + 0.5); g.lineTo(W, y + 0.5); g.stroke(); }
    g.imageSmoothingQuality = 'high';
    g.globalAlpha = alpha;
    g.drawImage(ink, 0, 0, W, H);
    return c;
  }
  const save = async (canvas, name) => {
    const blob = await new Promise((r) => canvas.toBlob(r, 'image/png'));
    await fetch(`/__save?name=${name}.png`, { method: 'POST', body: blob });
  };
  await save(compose(1, 1), 'story-blueprint');
  await save(compose(2, 1), 'story-blueprint-2x');
  await save(compose(1, 0.42), 'story-blueprint-soft');

  for (const m of meshes) m.visible = true;
  document.title = 'STORY_DONE';
  const el = document.querySelector('#loading');
  el.style.display = 'grid'; el.textContent = 'Story background saved to out/renders';
}
