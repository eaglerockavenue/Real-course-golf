// Pacific Dunes helpers: features, lidar queue, terrarium rings, Esri imagery canvases, 2-bit pages
window.LAT0 = 34.02656095; window.LON0 = -117.43205175;
window.KX = 111320 * Math.cos(LAT0 * Math.PI / 180); window.KY = 110574;
window.toXY = (lat, lon) => [(lon - LON0) * KX, (lat - LAT0) * KY];
window.toLL = (x, y) => [LAT0 + y / KY, LON0 + x / KX];
window.C = { toLL };
window.featOf = function (els) {
  const out = [];
  const kind = t => t.golf || (t.leisure === 'golf_course' ? 'golf_course' : t.natural === 'water' ? 'water' : t.natural === 'cliff' ? 'cliff' : t.natural === 'coastline' ? 'coastline' : t.natural === 'beach' ? 'beach' : t.highway ? 'path' : t.building ? 'building' : null);
  const P = g => g.map(q => { const [x, y] = toXY(q.lat, q.lon); return [Math.round(x * 2), Math.round(y * 2)]; });
  for (const e of els) {
    const t = e.tags || {}; const k = kind(t); if (!k) continue;
    const base = { k, id: e.id, ref: t.ref || '', par: t.par || '', hcp: t.handicap || '', n: t.name || '' };
    if (e.type === 'node') out.push({ ...base, p: P([e]) });
    else if (e.geometry) out.push({ ...base, p: P(e.geometry) });
    else if (e.members) for (const m of e.members) if (m.geometry) out.push({ ...base, role: m.role, p: P(m.geometry) });
  }
  return out;
};
window.R = { qdone: 0, qtotal: 0, qfail: 0 }; window.G = {}; window.Q = []; window.CX = {};
window.sleep = ms => new Promise(r => setTimeout(r, ms));
window.mkCtx = (lat0, lon0) => { const KX = 111320 * Math.cos(lat0 * Math.PI / 180), KY = 110574; return { toLL: (x, y) => [lat0 + y / KY, lon0 + x / KX] }; };
window.samp = async function (pts) {
  const body = new URLSearchParams({ geometry: JSON.stringify({ points: pts, spatialReference: { wkid: 4326 } }), geometryType: 'esriGeometryMultipoint', returnFirstValueOnly: 'true', interpolation: 'RSP_BilinearInterpolation', f: 'json' });
  for (let t = 0; t < 6; t++) {
    try {
      const r = await fetch('https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/getSamples', { method: 'POST', body, signal: AbortSignal.timeout(60000) });
      const j = await r.json(); if (!j.samples) throw new Error(JSON.stringify(j).slice(0, 120));
      const out = new Array(pts.length).fill(NaN); j.samples.forEach(s => out[s.locationId] = parseFloat(s.value)); return out;
    } catch (e) { R.serr = String(e).slice(0, 150); await sleep(2000 * (t + 1)); }
  }
  throw new Error('samp failed');
};
window.addGrid = function (c, X0, Y0, nx, ny, S, key, front) { const z = new Float32Array(nx * ny).fill(NaN); G[key] = { X0, Y0, nx, ny, S, z, left: nx * ny }; const jobs = []; let pts = [], a = 0;
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const [la, lo] = c.toLL(X0 + i * S, Y0 + j * S); pts.push([+lo.toFixed(7), +la.toFixed(7)]); if (pts.length === 400) { jobs.push({ key, a, pts }); a += 400; pts = []; } }
  if (pts.length) jobs.push({ key, a, pts }); R.qtotal += nx * ny; if (front) Q.unshift(...jobs); else Q.push(...jobs); return nx * ny; };
window.pump = function (P) { for (let w = 0; w < P; w++) (async () => { for (;;) { const job = Q.shift(); if (!job) { await sleep(500); continue; }
  try { const v = await samp(job.pts); const g = G[job.key]; v.forEach((z, k) => g.z[job.a + k] = z); g.left -= v.length; R.qdone += v.length; } catch (e) { R.qfail++; Q.push(job); await sleep(3000); } } })(); };
window.packGrid = function (g, sc) { const nx = g.nx, ny = g.ny, q = new Int32Array(nx * ny); for (let i = 0; i < q.length; i++) q[i] = Math.round(g.z[i] * sc); const out = [];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const r = q[j * nx + i] - (i ? q[j * nx + i - 1] : 0) - (j ? q[(j - 1) * nx + i] : 0) + (i && j ? q[(j - 1) * nx + i - 1] : 0); let u = r < 0 ? -2 * r - 1 : 2 * r; while (u >= 128) { out.push((u % 128) | 128); u = Math.floor(u / 128); } out.push(u); }
  return out; };
window.packAll = async function (obj) { const head = {}; const parts = []; let off = 0;
  for (const [name, o] of Object.entries(obj)) { let b; if (o.grid) { const g = G[o.grid]; b = Uint8Array.from(packGrid(g, o.sc)); head[name] = { t: 'g', X0: g.X0, Y0: g.Y0, nx: g.nx, ny: g.ny, S: g.S, sc: o.sc, off, len: b.length }; } else { b = new TextEncoder().encode(JSON.stringify(o.json)); head[name] = { t: 'j', off, len: b.length }; } parts.push(b); off += b.length; }
  const hb = new TextEncoder().encode(JSON.stringify(head)); const raw = new Uint8Array(4 + hb.length + off); new DataView(raw.buffer).setUint32(0, hb.length); raw.set(hb, 4); let p = 4 + hb.length; for (const b of parts) { raw.set(b, p); p += b.length; }
  const cs = new CompressionStream('deflate-raw'); const w = cs.writable.getWriter(); w.write(raw); w.close(); const body = new Uint8Array(await new Response(cs.readable).arrayBuffer());
  let chk = 0; for (let i = 0; i < body.length; i++) chk = (chk + body[i] * (i % 251 + 1)) % 4294967296;
  const all = new Uint8Array(8 + body.length); const dv = new DataView(all.buffer); dv.setUint32(0, body.length); dv.setUint32(4, chk); all.set(body, 8);
  const per = Math.floor((Math.floor(PCW / PB) * Math.floor(PCH / PB) - 8) / 4); window.PK = all; window.PPER = per; return { raw: raw.length, bytes: all.length, pages: Math.ceil(all.length / per), per }; };
window.showPage2 = function (p) { let c = document.getElementById('stg'); if (c) c.remove(); c = document.createElement('canvas'); c.id = 'stg'; c.width = 1485; c.height = 812;
  c.style.cssText = 'position:fixed;left:0;top:0;width:100vw;height:100vh;z-index:99999;image-rendering:pixelated;cursor:none'; document.body.appendChild(c); const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 1485, 812);
  const cols = Math.floor(PCW / PB); const LV = ['#000', '#555', '#aaa', '#fff']; const cell = (n, l) => { g.fillStyle = LV[l]; g.fillRect((n % cols) * PB, Math.floor(n / cols) * PB, PB, PB); };
  for (let k = 0; k < 8; k++) cell(k, k % 4); const d = PK.subarray(p * PPER, (p + 1) * PPER); for (let i = 0; i < d.length; i++) for (let s = 0; s < 4; s++) cell(8 + i * 4 + s, (d[i] >> (6 - 2 * s)) & 3); return d.length; };
window.PB = 4; window.PCW = 1280; window.PCH = 780;
window.SP = function (p) { let c = document.getElementById('stg'); if (c) c.remove(); c = document.createElement('canvas'); c.id = 'stg'; c.width = 1512; c.height = 788;
  c.style.cssText = 'position:fixed;left:0;top:0;width:100vw;height:100vh;z-index:99999;cursor:none'; document.body.appendChild(c); const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 1512, 788);
  const cols = Math.floor(PCW / PB); const LV = ['#000', '#555', '#aaa', '#fff']; const cell = (n, l) => { g.fillStyle = LV[l]; g.fillRect((n % cols) * PB, Math.floor(n / cols) * PB, PB, PB); };
  for (let k = 0; k < 8; k++) cell(k, k % 4); const d = PK.subarray(p * PPER, (p + 1) * PPER); for (let i = 0; i < d.length; i++) for (let s = 0; s < 4; s++) cell(8 + i * 4 + s, (d[i] >> (6 - 2 * s)) & 3); return d.length; };
// terrarium rings
window.TC = {};
window.tile = function (z, x, y) { const k = z + '/' + x + '/' + y;
  if (!TC[k]) TC[k] = new Promise((res, rej) => { const im = new Image(); im.crossOrigin = 'anonymous';
    im.onload = () => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.drawImage(im, 0, 0); res(g.getImageData(0, 0, 256, 256).data); };
    im.onerror = () => { delete TC[k]; rej(new Error('tile ' + k)); }; im.src = `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${k}.png`; });
  return TC[k]; };
window.elevAt = async function (lat, lon, z) {
  const n = 2 ** z, fx = (lon + 180) / 360 * n, lr = lat * Math.PI / 180, fy = (1 - Math.log(Math.tan(lr) + 1 / Math.cos(lr)) / Math.PI) / 2 * n;
  const tx = Math.floor(fx), ty = Math.floor(fy); let d; for (let t = 0; t < 4; t++) { try { d = await tile(z, tx, ty); break; } catch (e) { await sleep(1000); } }
  const px = Math.min(255, Math.floor((fx - tx) * 256)), py = Math.min(255, Math.floor((fy - ty) * 256)), k = (py * 256 + px) * 4;
  return d[k] * 256 + d[k + 1] + d[k + 2] / 256 - 32768; };
window.ring = async function (Rr, S, z, key) { const N = Math.round(2 * Rr / S) + 1, v = new Array(N * N); R[key] = 'pending';
  try { for (let j = 0; j < N; j++) { await Promise.all(Array.from({ length: N }, async (_, i) => { const [la, lo] = toLL(-Rr + i * S, -Rr + j * S); v[j * N + i] = Math.round(await elevAt(la, lo, z)); })); }
    R[key] = { R: Rr, S, N, v }; } catch (e) { R[key] = 'fail ' + e; } };
// Esri imagery drawn to a local-metre canvas: extent x0..x1, y0..y1, W x H px
window.IMG = {};
window.drawImg = async function (key, x0, x1, y0, y1, W, H, z) {
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, W, H);
  const n = 2 ** z, tx = lon => (lon + 180) / 360 * n, ty = lat => { const r = lat * Math.PI / 180; return (1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * n; };
  // pixel (px,py) -> local (x,y) -> tile coords; draw each tile with an affine fit (small area, so linear is fine)
  const [la0, lo0] = toLL(x0, y1), [la1, lo1] = toLL(x1, y0);
  const X0 = tx(lo0), X1 = tx(lo1), Y0 = ty(la0), Y1 = ty(la1); const sx = W / (X1 - X0), sy = H / (Y1 - Y0);
  const jobs = []; for (let ty_ = Math.floor(Y0); ty_ <= Math.floor(Y1); ty_++) for (let tx_ = Math.floor(X0); tx_ <= Math.floor(X1); tx_++) jobs.push([tx_, ty_]);
  IMG[key] = { cv, total: jobs.length, done: 0, fail: 0 };
  let next = 0; const worker = async () => { while (next < jobs.length) { const [a, b] = jobs[next++];
    for (let t = 0; t < 4; t++) { const ok = await new Promise(res => { const im = new Image(); im.onload = () => { g.drawImage(im, (a - X0) * sx, (b - Y0) * sy, sx + 0.6, sy + 0.6); res(1); }; im.onerror = () => res(0);
      im.src = `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${z}/${b}/${a}`; }); if (ok) { IMG[key].done++; break; } if (t === 3) IMG[key].fail++; await sleep(800); } } };
  await Promise.all(Array.from({ length: 12 }, worker)); return IMG[key].done + '/' + jobs.length + ' fail ' + IMG[key].fail; };
// show a W x H crop of an IMG canvas at 1:1 in the top-left of the viewport
window.showCv = function (key, cx, cy, w, h) { let c = document.getElementById('stg'); if (c) c.remove(); c = document.createElement('canvas'); c.id = 'stg'; c.width = 1512; c.height = 788;
  c.style.cssText = 'position:fixed;left:0;top:0;width:100vw;height:100vh;z-index:99999;cursor:none'; document.body.appendChild(c); const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 1512, 788);
  g.drawImage(IMG[key].cv, cx, cy, w, h, 0, 0, w, h); return 'ok'; };
'ok'
