// helpers injected into the Chrome tab for Sand Canyon
window.LAT0 = 34.3021236; window.LON0 = -118.8976111; window.CID = 875423008;
window.KX = 111320 * Math.cos(LAT0 * Math.PI / 180); window.KY = 110574;
window.toXY = (lat, lon) => [(lon - LON0) * KX, (lat - LAT0) * KY];
window.toLL = (x, y) => [LAT0 + y / KY, LON0 + x / KX];
window.sleep = ms => new Promise(r => setTimeout(r, ms));
window.enc = function (code, pts, closed) {
  let p = pts.map(q => { const [x, y] = toXY(q.lat, q.lon); return [Math.round(x), Math.round(y)]; });
  const o = []; for (const q of p) { if (o.length && o[o.length - 1][0] === q[0] && o[o.length - 1][1] === q[1]) continue; o.push(q); }
  if (closed && o.length > 2 && o[0][0] === o[o.length - 1][0] && o[0][1] === o[o.length - 1][1]) o.pop();
  let s = code, px = 0, py = 0; o.forEach((q, i) => { s += ' ' + (i ? (q[0] - px) + ',' + (q[1] - py) : q[0] + ',' + q[1]); px = q[0]; py = q[1]; }); return s;
};
window.geomOf = function (e) {
  if (e.geometry) return e.geometry;
  if (e.type === 'node') return [{ lat: e.lat, lon: e.lon }];
  if (e.members) { const m = e.members.find(m => m.role === 'outer' && m.geometry); return m ? m.geometry : null; }
  return null;
};
window.cent = g => { let a = 0, b = 0; g.forEach(q => { a += q.lat; b += q.lon; }); return [{ lat: a / g.length, lon: b / g.length }]; };
window.toGeo = function (els) {
  const L = { C: [], P: [], K: [], H: [], G: [], B: [], F: [], R: [], W: [], A: [], T: [] }; const hid = [];
  for (const e of els) {
    const t = e.tags || {}; const g = geomOf(e); if (!g || !g.length) continue;
    if (e.id === CID) L.C.push(enc('C', g, true));
    else if (t.golf === 'pin') L.P.push(enc('P', g.length > 1 ? cent(g) : g));
    else if (t.golf === 'hole') { L.H.push(enc('H' + t.ref + '/' + t.par + '/' + (t.handicap||0), g, false)); hid.push([e.id, t.name||'', t['golf:course:name']||'']); }
    else if (t.golf === 'green') L.G.push(enc('G', g, true));
    else if (t.golf === 'bunker') L.B.push(enc('B', g, true));
    else if (t.golf === 'fairway') L.F.push(enc('F', g, true));
    else if (t.golf === 'rough') L.R.push(enc('R', g, true));
    else if (t.golf === 'lateral_water_hazard') L.W.push(enc('W', g, true));
    else if (t.golf === 'water_hazard' || t.natural === 'water') L.A.push(enc('A', g, true));
    else if (t.golf === 'tee') L.T.push(enc('T', g.length > 1 ? cent(g) : g));
    else if (t.highway || t.golf === 'cartpath') L.K.push(enc('K', g, false));
  }
  return { geo: Object.values(L).flat().join('\n'), hid };
};
// USGS 3DEP lidar samples, pts = [[lon,lat],...]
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
window.grid = async function (X0, X1, Y0, Y1, S, key, B = 400, P = 4) {
  const nx = Math.round((X1 - X0) / S) + 1, ny = Math.round((Y1 - Y0) / S) + 1; const pts = [];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const [la, lo] = toLL(X0 + i * S, Y0 + j * S); pts.push([+lo.toFixed(7), +la.toFixed(7)]); }
  const out = new Float32Array(pts.length); let next = 0, done = 0; R[key] = 'pending';
  const worker = async () => { while (next < pts.length) { const a = next; next += B; const v = await samp(pts.slice(a, a + B)); v.forEach((z, k) => out[a + k] = z); done += v.length; R[key + '_p'] = done + '/' + pts.length; } };
  try { await Promise.all(Array.from({ length: P }, worker)); R[key] = { nx, ny, z: out }; } catch (e) { R[key] = 'fail ' + e; }
};
// terrarium tiles for the wider terrain
window.TC = {};
window.tile = function (z, x, y) {
  const k = z + '/' + x + '/' + y;
  if (!TC[k]) TC[k] = new Promise((res, rej) => { const im = new Image(); im.crossOrigin = 'anonymous';
    im.onload = () => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.drawImage(im, 0, 0); res(g.getImageData(0, 0, 256, 256).data); };
    im.onerror = () => { delete TC[k]; rej(new Error('tile ' + k)); }; im.src = `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${k}.png`; });
  return TC[k];
};
window.elevAt = async function (lat, lon, z) {
  const n = 2 ** z, fx = (lon + 180) / 360 * n, lr = lat * Math.PI / 180, fy = (1 - Math.log(Math.tan(lr) + 1 / Math.cos(lr)) / Math.PI) / 2 * n;
  const tx = Math.floor(fx), ty = Math.floor(fy); let d; for (let t = 0; t < 4; t++) { try { d = await tile(z, tx, ty); break; } catch (e) { await sleep(1000); } }
  const px = Math.min(255, Math.floor((fx - tx) * 256)), py = Math.min(255, Math.floor((fy - ty) * 256)), k = (py * 256 + px) * 4;
  return d[k] * 256 + d[k + 1] + d[k + 2] / 256 - 32768;
};
window.ring = async function (Rr, S, z, key) {
  const N = Math.round(2 * Rr / S) + 1, v = new Array(N * N); R[key] = 'pending';
  try { for (let j = 0; j < N; j++) { await Promise.all(Array.from({ length: N }, async (_, i) => { const [la, lo] = toLL(-Rr + i * S, -Rr + j * S); v[j * N + i] = Math.round(await elevAt(la, lo, z)); })); }
    R[key] = { R: Rr, S, N, v }; } catch (e) { R[key] = 'fail ' + e; }
};
// imagery staging: local box -> NAIP exportImage
window.merc = (lat, lon) => [lon * 20037508.34 / 180, Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360)) * 6378137];
window.naip = function (x0, y0, x1, y1, w, h) {
  const a = merc(...toLL(x0, y0)), b = merc(...toLL(x1, y1));
  return `https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/exportImage?bbox=${a[0]},${a[1]},${b[0]},${b[1]}&bboxSR=3857&imageSR=3857&size=${w},${h}&format=jpg&f=image`;
};
window.stage = function (list) { // list of {x0,y0,x1,y1,w,h,cx,cy,cw,ch}
  let d = document.getElementById('stg'); if (d) d.remove(); d = document.createElement('div'); d.id = 'stg';
  d.style.cssText = 'position:fixed;left:0;top:0;width:3124px;height:1121px;background:#000;z-index:99999;overflow:hidden'; document.body.appendChild(d);
  R.st = 0; R.stn = list.length;
  list.forEach(p => { const im = new Image(); im.style.cssText = `position:absolute;left:${p.cx}px;top:${p.cy}px;width:${p.cw}px;height:${p.ch}px`; let tries = 0;
    const go = () => { im.src = naip(p.x0, p.y0, p.x1, p.y1, p.w, p.h) + '&_=' + tries; };
    im.onload = () => { R.st++; }; im.onerror = () => { if (++tries < 6) setTimeout(go, 1500); else R.st = -99; }; go(); d.appendChild(im); });
};
// bits pages
window.mkBits = async function (str) {
  const cs = new Blob([str]).stream().pipeThrough(new CompressionStream('deflate-raw')); const buf = new Uint8Array(await new Response(cs).arrayBuffer());
  const all = new Uint8Array(buf.length + 4); new DataView(all.buffer).setUint32(0, buf.length); all.set(buf, 4); window.BITS = all;
  const per = Math.floor(3124 / 8) * Math.floor(1121 / 8) / 8; return { bytes: all.length, pages: Math.ceil(all.length / per) };
};
window.showPage = function (p) {
  let c = document.getElementById('stg'); if (c) c.remove(); c = document.createElement('canvas'); c.id = 'stg'; c.width = 3124; c.height = 1121;
  c.style.cssText = 'position:fixed;left:0;top:0;z-index:99999'; document.body.appendChild(c); const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 3124, 1121); g.fillStyle = '#000';
  const cols = Math.floor(3124 / 8), rows = Math.floor(1121 / 8), per = cols * rows / 8, a = BITS.subarray(p * per, (p + 1) * per);
  for (let k = 0; k < a.length * 8; k++) if (a[k >> 3] & (128 >> (k & 7))) g.fillRect((k % cols) * 8, Math.floor(k / cols) * 8, 8, 8);
};


window.aPiece=async (i,j)=>{const X0=-1430+i*1562, Y1=840-j*560; stage([0,1].map(h=>({x0:X0+h*781,y0:Y1-560,x1:X0+(h+1)*781,y1:Y1,w:781,h:560,cx:h*1562,cy:0,cw:1562,ch:1120}))); await sleep(200); for(let k=0;k<80&&R.st<2;k++) await sleep(500); await sleep(600); return 'st='+R.st;};
window.farHalf=async j=>{const Y1=7200-j*7200; stage([0,1].map(h=>({x0:-7200+h*7200,y0:Y1-7200,x1:h*7200,y1:Y1,w:560,h:560,cx:h*1120,cy:0,cw:1120,ch:1120}))); await sleep(200); for(let k=0;k<80&&R.st<2;k++) await sleep(500); await sleep(600); return 'st='+R.st;};
window.midRow=async j=>{const Y1=3000-j*2000; stage([0,1].map(h=>({x0:-3000+h*3000,y0:Y1-2000,x1:h*3000,y1:Y1,w:780,h:520,cx:h*1560,cy:0,cw:1560,ch:1040}))); await sleep(200); for(let k=0;k<80&&R.st<2;k++) await sleep(500); await sleep(600); return 'st='+R.st;};
const bb='34.293,-118.915,34.311,-118.880';
ovp(`[out:json][timeout:60];(way(${CID});nwr["golf"](${bb});nwr["natural"="water"](${bb});way["highway"~"path|service|footway|track|cycleway"](${bb}););out geom tags;`,'f');
grid(-1600,1600,-940,940,20,'g'); ring(7200,200,12,'far'); ring(3000,50,14,'mid');
'started'
