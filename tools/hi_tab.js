// generic lidar helper: contexts, shared queue, 2-bit page transfer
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
window.PB = 4; window.PCW = 1485; window.PCH = 784;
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
'ok'
