const HAZE = new THREE.Color('#cfd6dc');
scene.fog = new THREE.Fog(HAZE, 1400, 7600);
(function sky() {
  const c = document.createElement('canvas'); c.width = 4; c.height = 512; const g = c.getContext('2d');
  const gr = g.createLinearGradient(0, 0, 0, 512); gr.addColorStop(0, '#3f79b8'); gr.addColorStop(0.42, '#86b0d6'); gr.addColorStop(0.6, '#c6d4de'); gr.addColorStop(0.68, '#d6dade'); gr.addColorStop(1, '#cfd6dc');
  g.fillStyle = gr; g.fillRect(0, 0, 4, 512); scene.background = new THREE.CanvasTexture(c);
})();
scene.add(new THREE.HemisphereLight(0xe4eef7, 0x7d6a4c, 0.82));
const sun = new THREE.DirectionalLight(0xfff0d8, 0.85); sun.position.set(-600, 620, 250); scene.add(sun);

/* fine grass/soil detail so the photo stays crisp at ball level */
const DETAIL = (function () {
  const N = 256, c = document.createElement('canvas'); c.width = c.height = N; const g = c.getContext('2d'); const r = seeded(4242);
  g.fillStyle = '#808080'; g.fillRect(0, 0, N, N);
  for (let i = 0; i < 9000; i++) { const x = r() * N, y = r() * N, l = 2 + r() * 6, a = (r() - .5) * 0.9, v = 90 + r() * 80 | 0; g.strokeStyle = `rgba(${v},${v},${v},${0.25 + r() * 0.35})`; g.lineWidth = 0.6 + r() * 0.8; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.sin(a) * l, y - Math.cos(a) * l); g.stroke(); }
  for (let i = 0; i < 2500; i++) { const v = 60 + r() * 140 | 0; g.fillStyle = `rgba(${v},${v},${v},0.35)`; g.fillRect(r() * N, r() * N, 1 + r() * 1.5, 1 + r() * 1.5); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t;
})();
function photoMaterial(tex, detail) {
  const m = new THREE.MeshLambertMaterial({ map: tex });
  if (detail) m.onBeforeCompile = sh => {
    sh.uniforms.detailMap = { value: DETAIL };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D detailMap; varying vec3 vWP;')
      .replace('#include <map_fragment>', `#include <map_fragment>
        float dd = length(vWP - cameraPosition);
        float d1 = texture2D(detailMap, vWP.xz * 0.42).r, d2 = texture2D(detailMap, vWP.xz * 0.09).r;
        float k = clamp(1.0 - dd / 160.0, 0.0, 1.0);
        diffuseColor.rgb *= mix(1.0, mix(0.78, 1.22, d1 * 0.65 + d2 * 0.35), 0.55 * k + 0.15);`);
  };
  return m;
}
function loadImage(src) { return new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = () => rej(new Error('Could not load ' + src)); im.src = src; }); }
async function loadAssets(key) {
  const [aer, far, farH, trees] = await Promise.all([loadImage(`assets/${key}_aerial.jpg`), loadImage(`assets/${key}_far.jpg`), fetch(`assets/${key}_far.json`).then(r => r.json()), fetch(`assets/${key}_trees.json`).then(r => r.json())]);
  const pc = document.createElement('canvas'); pc.width = aer.width; pc.height = aer.height; const pg = pc.getContext('2d', { willReadFrequently: true }); pg.drawImage(aer, 0, 0);
  let px = null; try { px = pg.getImageData(0, 0, aer.width, aer.height).data; } catch (e) { px = null; }
  return { aer, far, farH, trees, px };
}
function aerialColor(x, y) {
  const ex = COURSES[S.course].aerial; if (!AER.px) return null; const W = AER.aer.width, H = AER.aer.height;
  const i = Math.floor((x - ex[0]) / (ex[1] - ex[0]) * W), j = Math.floor((ex[3] - y) / (ex[3] - ex[2]) * H);
  if (i < 0 || j < 0 || i >= W || j >= H) return null; const k = (j * W + i) * 4; return [AER.px[k], AER.px[k + 1], AER.px[k + 2]];
}
/* draw the photo (and the wider regional photo under it) into a canvas covering bb */
function drawPhoto(g, bb, ppm) {
  const X = x => (x - bb.x0) * ppm, Y = y => (bb.y1 - y) * ppm; const R = AER.farH.R; const ex = COURSES[S.course].aerial;
  g.drawImage(AER.far, X(-R), Y(R), 2 * R * ppm, 2 * R * ppm);
  g.drawImage(AER.aer, X(ex[0]), Y(ex[3]), (ex[1] - ex[0]) * ppm, (ex[3] - ex[2]) * ppm);
}
let farGroup = null;
function buildSurroundings() {
  if (farGroup) { scene.remove(farGroup); farGroup.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) { if (o.material.map) o.material.map.dispose(); o.material.dispose(); } }); }
  farGroup = new THREE.Group(); scene.add(farGroup);
  // regional mountains from the 200 m heightmap, textured with the regional photo
  const F = AER.farH; const N = F.N, R = F.R;
  const pos = new Float32Array(N * N * 3), uv = new Float32Array(N * N * 2); const idx = [];
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const x = -R + i * F.S, y = -R + j * F.S, k = j * N + i; let z = F.v[k];
    if (x > E.X0 + 60 && x < E.X1 - 60 && y > E.Y0 + 60 && y < E.Y1 - 60) z = baseH(x, y) - 30; // tucked under the detailed terrain
    pos[k * 3] = x; pos[k * 3 + 1] = z - ZB - 2; pos[k * 3 + 2] = -y; uv[k * 2] = i / (N - 1); uv[k * 2 + 1] = j / (N - 1);
  }
  for (let j = 0; j < N - 1; j++) for (let i = 0; i < N - 1; i++) { const a = j * N + i, b = a + 1, c = a + N, d = c + 1; idx.push(a, b, c, b, d, c); }
  const g1 = new THREE.BufferGeometry(); g1.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g1.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g1.setIndex(idx); g1.computeVertexNormals();
  const ft = new THREE.Texture(AER.far); ft.needsUpdate = true; ft.anisotropy = 4;
  farGroup.add(new THREE.Mesh(g1, photoMaterial(ft, false)));
  // the canyon around the course: 20 m mesh on the detailed elevation, textured with the course photo
  const step = 20; const nx = Math.round((E.X1 - E.X0) / step) + 1, ny = Math.round((E.Y1 - E.Y0) / step) + 1;
  const p2 = new Float32Array(nx * ny * 3), u2 = new Float32Array(nx * ny * 2); const i2 = [];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const x = E.X0 + i * step, y = E.Y0 + j * step, k = j * nx + i; p2[k * 3] = x; p2[k * 3 + 1] = baseH(x, y) - ZB - 0.9; p2[k * 3 + 2] = -y; u2[k * 2] = i / (nx - 1); u2[k * 2 + 1] = j / (ny - 1); }
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) { const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1; i2.push(a, b, c, b, d, c); }
  const g2 = new THREE.BufferGeometry(); g2.setAttribute('position', new THREE.BufferAttribute(p2, 3)); g2.setAttribute('uv', new THREE.BufferAttribute(u2, 2)); g2.setIndex(i2); g2.computeVertexNormals();
  const bb = { x0: E.X0, x1: E.X1, y0: E.Y0, y1: E.Y1 }; const ppm = Math.min(1.2, 2048 / Math.max(E.X1 - E.X0, E.Y1 - E.Y0));
  const cv = document.createElement('canvas'); cv.width = Math.ceil((E.X1 - E.X0) * ppm); cv.height = Math.ceil((E.Y1 - E.Y0) * ppm); drawPhoto(cv.getContext('2d'), bb, ppm);
  const mt = new THREE.CanvasTexture(cv); mt.anisotropy = 4;
  farGroup.add(new THREE.Mesh(g2, photoMaterial(mt, true)));
}

/* ---------------- per-hole build ---------------- */
let holeGroup = null, cur = null;
function treesIn(bb) {
  const out = [];
  for (const t of TREES) if (inBB(bb, t.x, t.y)) out.push(t);
  return out;
}
function paintHole(hole, bb) {
  const W = bb.x1 - bb.x0, Hh = bb.y1 - bb.y0; const ppm = Math.min(3.2, 2048 / Math.max(W, Hh));
  const cv = document.createElement('canvas'); cv.width = Math.ceil(W * ppm); cv.height = Math.ceil(Hh * ppm); const g = cv.getContext('2d');
  g.imageSmoothingQuality = 'high'; drawPhoto(g, bb, ppm);
  const X = x => (x - bb.x0) * ppm, Y = y => (bb.y1 - y) * ppm;
  const path = poly => { g.beginPath(); poly.forEach((p, i) => i ? g.lineTo(X(p[0]), Y(p[1])) : g.moveTo(X(p[0]), Y(p[1]))); g.closePath(); };
  const vis = b => !(b.x1 < bb.x0 || b.x0 > bb.x1 || b.y1 < bb.y0 || b.y0 > bb.y1);
  // light touch-ups so the play surfaces read clearly and match the physics
  g.globalCompositeOperation = 'soft-light';
  for (const gg of greens) if (vis(gg.bbW)) { path(g, gg.poly); g.fillStyle = 'rgba(90,190,70,0.55)'; g.fill(); }
  g.globalCompositeOperation = 'source-over';
  for (const b of bunkers) if (vis(b.bb)) { path(g, b.poly); g.fillStyle = 'rgba(238,226,196,0.42)'; g.fill(); }
  for (const w of ponds) if (vis(w.bb)) { path(g, w.poly); g.fillStyle = 'rgba(30,62,72,0.25)'; g.fill(); }
  const tex = new THREE.CanvasTexture(cv); tex.anisotropy = renderer.capabilities.getMaxAnisotropy ? Math.min(8, renderer.capabilities.getMaxAnisotropy()) : 4;
  return { tex, ppm };
}
function buildHole(hi, extra) {
  const hole = holes[hi];
  const pts = hole.line.concat([hole.green.c]); if (extra) pts.push(extra);
  const bb = bboxOf(pts, 115); bb.x0 = Math.max(bb.x0, E.X0 + 1); bb.x1 = Math.min(bb.x1, E.X1 - 1); bb.y0 = Math.max(bb.y0, E.Y0 + 1); bb.y1 = Math.min(bb.y1, E.Y1 - 1);
  if (holeGroup) { scene.remove(holeGroup); holeGroup.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) { if (o.material.map) o.material.map.dispose(); o.material.dispose(); } }); }
  holeGroup = new THREE.Group(); scene.add(holeGroup);
  const paint = paintHole(hole, bb);
  const step = 3; const nx = Math.ceil((bb.x1 - bb.x0) / step) + 1, ny = Math.ceil((bb.y1 - bb.y0) / step) + 1;
  const pos = new Float32Array(nx * ny * 3), uv = new Float32Array(nx * ny * 2);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const x = Math.min(bb.x1, bb.x0 + i * step), y = Math.min(bb.y1, bb.y0 + j * step); const k = j * nx + i; pos[k * 3] = x; pos[k * 3 + 1] = height(x, y) - ZB; pos[k * 3 + 2] = -y; uv[k * 2] = (x - bb.x0) / (bb.x1 - bb.x0); uv[k * 2 + 1] = (y - bb.y0) / (bb.y1 - bb.y0); }
  const idx = new Uint32Array((nx - 1) * (ny - 1) * 6); let q = 0;
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) { const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1; idx[q++] = a; idx[q++] = b; idx[q++] = c; idx[q++] = b; idx[q++] = d; idx[q++] = c; }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.setIndex(new THREE.BufferAttribute(idx, 1)); geo.computeVertexNormals();
  const terrain = new THREE.Mesh(geo, photoMaterial(paint.tex, true)); holeGroup.add(terrain);
  // trees stand where the photo shows them; canopy colour is sampled from the photo
  const trees = treesIn(bb); const nT = trees.length;
  const canopy = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), new THREE.MeshPhongMaterial({ color: 0xffffff, flatShading: true, shininess: 0, specular: 0x000000 }), Math.max(1, nT * 2));
  const trunks = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.16, 0.26, 1, 6), new THREE.MeshLambertMaterial({ color: 0x564636 }), Math.max(1, nT));
  const m4 = new THREE.Matrix4(), qn = new THREE.Quaternion(), sc = new THREE.Vector3(), col = new THREE.Color(), up = new THREE.Vector3(0, 1, 0); const rr = seeded(hole.n * 31 + 7);
  let ci = 0;
  trees.forEach((t, i) => {
    const gz = height(t.x, t.y) - ZB; const vr = Math.min(t.r * 0.85, t.h1 * 0.42); const trunkH = t.h1 - vr * 1.2;
    m4.compose(new THREE.Vector3(t.x, gz + trunkH / 2, -t.y), qn.setFromAxisAngle(up, rr() * 6), sc.set(t.r / 4, trunkH, t.r / 4)); trunks.setMatrixAt(i, m4);
    const pc = aerialColor(t.x, t.y); const base = pc ? col.setRGB(pc[0] / 255, pc[1] / 255, pc[2] / 255) : col.set('#4f5c33');
    base.offsetHSL(0, 0.05, 0.03);
    for (let k = 0; k < 2; k++) {
      const s = k ? 0.72 : 1; const ox = k ? (rr() - .5) * t.r * 0.6 : 0, oz = k ? (rr() - .5) * t.r * 0.6 : 0;
      m4.compose(new THREE.Vector3(t.x + ox, gz + t.h1 - vr * (k ? 0.7 : 1), -t.y + oz), qn.setFromAxisAngle(up, rr() * 6), sc.set(t.r * s, vr * s, t.r * s));
      canopy.setMatrixAt(ci, m4); const c2 = base.clone().offsetHSL(0, 0, k ? 0.05 : (rr() - .5) * 0.04); canopy.setColorAt(ci, c2); ci++;
    }
  });
  canopy.count = ci; trunks.count = nT;
  if (nT) { holeGroup.add(canopy); holeGroup.add(trunks); }
  // flag
  const pz = height(hole.pin[0], hole.pin[1]);
  const flag = new THREE.Group(); flag.position.copy(V3(hole.pin[0], hole.pin[1], pz));
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 2.3, 6), new THREE.MeshLambertMaterial({ color: 0xf4f1e8 })); pole.position.y = 1.15; flag.add(pole);
  const cloth = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.42), new THREE.MeshLambertMaterial({ color: 0xe0612f, side: THREE.DoubleSide })); cloth.position.set(0.31, 2.05, 0); flag.add(cloth);
  const cup = new THREE.Mesh(new THREE.CircleGeometry(0.075, 20), new THREE.MeshBasicMaterial({ color: 0x1b1b14 })); cup.rotation.x = -Math.PI / 2; cup.position.y = 0.02; flag.add(cup);
  holeGroup.add(flag);
  cur = { hole, hi, bb, terrain, flora: { trees: trees.filter(t => t.r >= 2.2).map(t => ({ x: t.x, y: t.y, r: t.r * 0.85, h0: 1.4, h1: t.h1 })) }, flag, cloth, paint };
}
async function loadCourse(key) {
  if (S.course === key && AER) return;
  $('loading').textContent = `Loading ${COURSES[key].name}…`; $('loading').classList.add('show');
  S.course = key; buildFeatures(key);
  AER = await loadAssets(key);
  TREES = [];
  const a = AER.trees;
  for (let i = 0; i < a.length; i += 3) {
    const x = a[i], y = a[i + 1], r = a[i + 2] / 10; const s = surfaceAt(x, y);
    if (s === 'green' || s === 'bunker' || s === 'tee' || s === 'water') continue;
    if (r < 2.2 && (s === 'fairway' || s === 'fringe')) continue;
    TREES.push({ x, y, r: Math.min(r, 8), h1: clamp(2.2 + r * 1.9, 3, 17) });
  }
  buildSurroundings();
  $('loading').classList.remove('show'); $('loading').textContent = 'Building the hole…';
}
