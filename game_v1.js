'use strict';
/* Rustic Canyon: a WGT-style golf game built from OpenStreetMap course data and USGS elevation. */
const M2Y = 1.09361, G = 9.81, ZB = 200, KD = 0.0047;
const A64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const smooth = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
const lerp = (a, b, t) => a + (b - a) * t;
function seeded(s) { let t = s >>> 0; return () => { t = (Math.imul(t, 1664525) + 1013904223) >>> 0; return t / 4294967296; }; }

/* ---------------- data ---------------- */
function parseGeo(txt) {
  const D = { course: null, pins: [], paths: [], holes: [], greens: [], bunkers: [], tees: [], fairways: [], water: [], rough: [] };
  for (const raw of txt.trim().split('\n')) {
    const parts = raw.trim().split(' '); const head = parts[0]; const k = head[0]; const meta = head.slice(1).split('/');
    const pts = []; let x = 0, y = 0;
    parts.slice(1).forEach((p, i) => { const [a, b] = p.split(',').map(Number); if (i === 0) { x = a; y = b; } else { x += a; y += b; } pts.push([x, y]); });
    if (k === 'C') D.course = pts; else if (k === 'P') D.pins.push(pts[0]); else if (k === 'K') D.paths.push(pts);
    else if (k === 'H') D.holes.push({ n: +meta[0], par: +meta[1], hcp: +meta[2], line: pts });
    else if (k === 'G') D.greens.push(pts); else if (k === 'B') D.bunkers.push(pts); else if (k === 'T') D.tees.push(pts[0]);
    else if (k === 'F') D.fairways.push(pts); else if (k === 'W') D.water.push(pts); else if (k === 'R') D.rough.push(pts);
  }
  D.holes.sort((a, b) => a.n - b.n); return D;
}
function parseElev(txt) {
  const L = txt.trim().split('\n'); const [S, X0, X1, Y0, Y1, mn] = L[0].split(' ')[1].split(',').map(Number);
  const nx = (X1 - X0) / S + 1, ny = (Y1 - Y0) / S + 1; const idx = {}; for (let i = 0; i < 64; i++) idx[A64[i]] = i;
  const z = new Float32Array(nx * ny); const s = L[1];
  for (let i = 0; i < nx * ny; i++) z[i] = mn + (idx[s[2 * i]] * 64 + idx[s[2 * i + 1]]) / 10;
  const fits = L[2].slice(5).split(';').map(t => t.split(',').map(Number));
  return { S, X0, Y0, X1, Y1, nx, ny, z, fits };
}
const D = parseGeo(document.getElementById('geo').textContent);
const E = parseElev(document.getElementById('elev').textContent);

/* ---------------- geometry helpers ---------------- */
function bboxOf(pts, m = 0) { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const p of pts) { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); } return { x0: x0 - m, y0: y0 - m, x1: x1 + m, y1: y1 + m }; }
const inBB = (b, x, y) => x >= b.x0 && x <= b.x1 && y >= b.y0 && y <= b.y1;
function pip(x, y, poly) { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const xi = poly[i][0], yi = poly[i][1], xj = poly[j][0], yj = poly[j][1]; if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)) c = !c; } return c; }
function segDist(px, py, ax, ay, bx, by) { const dx = bx - ax, dy = by - ay; const L2 = dx * dx + dy * dy || 1e-9; let t = ((px - ax) * dx + (py - ay) * dy) / L2; t = clamp(t, 0, 1); return [Math.hypot(ax + t * dx - px, ay + t * dy - py), t]; }
function edgeDist(x, y, poly) { let m = 1e9; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) m = Math.min(m, segDist(x, y, poly[j][0], poly[j][1], poly[i][0], poly[i][1])[0]); return m; }
function lineDist(x, y, line) { let best = 1e9, bs = 0, acc = 0; for (let i = 1; i < line.length; i++) { const a = line[i - 1], b = line[i]; const L = Math.hypot(b[0] - a[0], b[1] - a[1]); const [d, t] = segDist(x, y, a[0], a[1], b[0], b[1]); if (d < best) { best = d; bs = acc + t * L; } acc += L; } return { d: best, s: bs }; }
function lineLen(line) { let L = 0; for (let i = 1; i < line.length; i++) L += Math.hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1]); return L; }
function pointAt(line, s) { let acc = 0; for (let i = 1; i < line.length; i++) { const a = line[i - 1], b = line[i]; const L = Math.hypot(b[0] - a[0], b[1] - a[1]); if (acc + L >= s || i === line.length - 1) { const t = L ? clamp((s - acc) / L, 0, 1) : 0; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (b[0] - a[0]) / (L || 1), (b[1] - a[1]) / (L || 1)]; } acc += L; } return [line[0][0], line[0][1], 0, 1]; }
function subLine(line, s0, s1, step = 4) { const out = []; for (let s = s0; s < s1; s += step) { const p = pointAt(line, s); out.push([p[0], p[1]]); } const p = pointAt(line, s1); out.push([p[0], p[1]]); return out; }
const centroid = pts => [pts.reduce((s, p) => s + p[0], 0) / pts.length, pts.reduce((s, p) => s + p[1], 0) / pts.length];
const dist2 = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

/* ---------------- terrain ---------------- */
function gridZ(i, j) { i = clamp(i, 0, E.nx - 1); j = clamp(j, 0, E.ny - 1); return E.z[j * E.nx + i]; }
const cr = (p0, p1, p2, p3, t) => p1 + 0.5 * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0)));
function baseH(x, y) {
  const gx = (x - E.X0) / E.S, gy = (y - E.Y0) / E.S; const ix = Math.floor(gx), iy = Math.floor(gy); const fx = gx - ix, fy = gy - iy;
  const r0 = cr(gridZ(ix - 1, iy - 1), gridZ(ix, iy - 1), gridZ(ix + 1, iy - 1), gridZ(ix + 2, iy - 1), fx);
  const r1 = cr(gridZ(ix - 1, iy), gridZ(ix, iy), gridZ(ix + 1, iy), gridZ(ix + 2, iy), fx);
  const r2 = cr(gridZ(ix - 1, iy + 1), gridZ(ix, iy + 1), gridZ(ix + 1, iy + 1), gridZ(ix + 2, iy + 1), fx);
  const r3 = cr(gridZ(ix - 1, iy + 2), gridZ(ix, iy + 2), gridZ(ix + 1, iy + 2), gridZ(ix + 2, iy + 2), fx);
  return cr(r0, r1, r2, r3, fy);
}
function hash(i, j) { let h = (Math.imul(i, 374761393) + Math.imul(j, 668265263)) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
function vnoise(x, y) { const i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j; const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy); const a = hash(i, j), b = hash(i + 1, j), c = hash(i, j + 1), d = hash(i + 1, j + 1); return (a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v) * 2 - 1; }

/* ---------------- features ---------------- */
const greens = D.greens.map(poly => {
  const c = centroid(poly); let fit = E.fits[0], bd = 1e9; for (const f of E.fits) { const d = Math.hypot(f[0] - c[0], f[1] - c[1]); if (d < bd) { bd = d; fit = f; } }
  const rad = Math.max(...poly.map(p => dist2(p, c)));
  // greens are built flatter than the hillside under them: keep the tilt direction, cap the grade near 2.5%
  const gr = Math.hypot(fit[3], fit[4]); const k = gr > 0.025 ? 0.025 / gr : 1; fit = [fit[0], fit[1], fit[2], fit[3] * k, fit[4] * k, fit[5] * 0.35, fit[6] * 0.35, fit[7] * 0.35];
  return { poly, c, fit, rad, bb: bboxOf(poly), bbF: bboxOf(poly, 3), bbW: bboxOf(poly, 10), h0: baseH(fit[0], fit[1]) };
});
const bunkers = D.bunkers.map(poly => ({ poly, bb: bboxOf(poly) }));
const water = D.water.map(poly => ({ poly, bb: bboxOf(poly) }));
const fairways = D.fairways.map(poly => ({ poly, bb: bboxOf(poly) }));
const roughs = D.rough.map(poly => ({ poly, bb: bboxOf(poly) }));
const course = D.course;
const holes = D.holes.map(h => {
  const L = lineLen(h.line); const end = h.line[h.line.length - 1];
  let green = greens[0], bd = 1e9; for (const g of greens) { const d = dist2(g.c, end); if (d < bd) { bd = d; green = g; } }
  let pin = D.pins[0]; bd = 1e9; for (const p of D.pins) { const d = dist2(p, end); if (d < bd) { bd = d; pin = p; } }
  const hw = h.par === 3 ? 13 : 23;
  const s0 = h.par === 3 ? Math.max(0, L - 50) : Math.min(150, L * 0.4), s1 = L - green.rad * 0.5;
  const corr = subLine(h.line, s0, s1);
  return { ...h, len: L, green, pin, hw, corr, cbb: bboxOf(corr, hw + 1), rbb: bboxOf(corr, hw + 11) };
});
greens.forEach(g => g.hole = holes.find(h => h.green === g));
const teeBoxes = D.tees.map(c => {
  let best = holes[0], bd = 1e9; for (const h of holes) { const d = dist2(h.line[0], c); if (d < bd) { bd = d; best = h; } }
  const a = best.line[0], b = best.line[1]; const L = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const t = { c, dx: (b[0] - a[0]) / L, dy: (b[1] - a[1]) / L, hl: 6.5, hw: 4.5 }; t.bb = bboxOf([c], 8); t.bbW = bboxOf([c], 13); t.h0 = baseH(c[0], c[1]); return t;
});
function teeLocal(t, x, y) { const rx = x - t.c[0], ry = y - t.c[1]; return [Math.abs(rx * t.dx + ry * t.dy) - t.hl, Math.abs(-rx * t.dy + ry * t.dx) - t.hw]; }
function teeDist(t, x, y) { const [a, b] = teeLocal(t, x, y); return Math.hypot(Math.max(a, 0), Math.max(b, 0)) + Math.min(Math.max(a, b), 0); }

function height(x, y) {
  let h = baseH(x, y);
  let n = 0.32 * vnoise(x / 26 + 11.3, y / 26 - 7.1) + 0.12 * vnoise(x / 9 + 3.7, y / 9 + 1.9);
  let wg = 0;
  for (const g of greens) {
    if (!inBB(g.bbW, x, y)) continue;
    const inside = pip(x, y, g.poly); const w = inside ? 1 : smooth(1 - edgeDist(x, y, g.poly) / 9);
    if (w > 0) { const f = g.fit; const dx = x - f[0], dy = y - f[1]; const dev = clamp(f[3] * dx + f[4] * dy + f[5] * dx * dx + f[6] * dx * dy + f[7] * dy * dy, -0.9, 0.9); h = h * (1 - w) + (g.h0 + dev) * w; wg = Math.max(wg, w); }
  }
  n *= 1 - wg * 0.86;
  for (const t of teeBoxes) { if (!inBB(t.bbW, x, y)) continue; const w = smooth(1 - teeDist(t, x, y) / 5); if (w > 0) { h = h * (1 - w) + (t.h0 + 0.35) * w; n *= 1 - w; } }
  h += n;
  for (const b of bunkers) { if (!inBB(b.bb, x, y)) continue; if (pip(x, y, b.poly)) h -= 0.55 * Math.min(1, edgeDist(x, y, b.poly) / 1.6); }
  return h;
}
function grad(x, y) { const e = 0.35; return [(height(x + e, y) - height(x - e, y)) / (2 * e), (height(x, y + e) - height(x, y - e)) / (2 * e)]; }

function surfaceAt(x, y) {
  for (const g of greens) if (inBB(g.bb, x, y) && pip(x, y, g.poly)) return 'green';
  for (const b of bunkers) if (inBB(b.bb, x, y) && pip(x, y, b.poly)) return 'bunker';
  for (const t of teeBoxes) if (inBB(t.bb, x, y)) { const [a, b] = teeLocal(t, x, y); if (a < 0 && b < 0) return 'tee'; }
  for (const w of water) if (inBB(w.bb, x, y) && pip(x, y, w.poly)) return 'hazard';
  for (const g of greens) if (inBB(g.bbF, x, y) && edgeDist(x, y, g.poly) < 2.2) return 'fringe';
  for (const f of fairways) if (inBB(f.bb, x, y) && pip(x, y, f.poly)) return 'fairway';
  for (const h of holes) if (inBB(h.cbb, x, y) && lineDist(x, y, h.corr).d < h.hw) return 'fairway';
  for (const r of roughs) if (inBB(r.bb, x, y) && pip(x, y, r.poly)) return 'rough';
  for (const h of holes) if (inBB(h.rbb, x, y) && lineDist(x, y, h.corr).d < h.hw + 10) return 'rough';
  for (const g of greens) if (dist2(g.c, [x, y]) < g.rad + 12) return 'rough';
  if (!pip(x, y, course)) return 'ob';
  return 'native';
}
const SURF = {
  green: { e: .17, f: .55, mu: .058, lie: 1, name: 'Green' },
  fringe: { e: .25, f: .45, mu: .13, lie: 1, name: 'Fringe' },
  fairway: { e: .2, f: .5, mu: .14, lie: 1, name: 'Fairway' },
  tee: { e: .2, f: .5, mu: .14, lie: 1, name: 'Tee box' },
  rough: { e: .16, f: .65, mu: .34, lie: .88, name: 'Rough' },
  native: { e: .20, f: .55, mu: .55, lie: .72, name: 'Native area' },
  bunker: { e: .04, f: .92, mu: 1.4, lie: .7, name: 'Bunker' },
  hazard: { e: .10, f: .70, mu: .6, lie: 1, name: 'Barranca' },
  ob: { e: .20, f: .50, mu: .5, lie: 1, name: 'Out of bounds' },
};

/* ---------------- clubs & flight ---------------- */
const CLUBS = [
  { n: 'Driver', s: 'D', carry: 245, la: 11.5, kl: 0.0022, spin: 0 },
  { n: '3 Wood', s: '3W', carry: 225, la: 12.5, kl: 0.0025, spin: .05 },
  { n: '5 Wood', s: '5W', carry: 210, la: 13.5, kl: 0.0028, spin: .08 },
  { n: '4 Hybrid', s: '4H', carry: 195, la: 14.5, kl: 0.003, spin: .1 },
  { n: '5 Iron', s: '5i', carry: 182, la: 15.5, kl: 0.0032, spin: .14 },
  { n: '6 Iron', s: '6i', carry: 171, la: 17, kl: 0.0034, spin: .17 },
  { n: '7 Iron', s: '7i', carry: 160, la: 19, kl: 0.0036, spin: .2 },
  { n: '8 Iron', s: '8i', carry: 148, la: 21.5, kl: 0.0038, spin: .24 },
  { n: '9 Iron', s: '9i', carry: 136, la: 24, kl: 0.004, spin: .28 },
  { n: 'Pitching Wedge', s: 'PW', carry: 124, la: 27, kl: 0.0042, spin: .32 },
  { n: 'Gap Wedge', s: 'GW', carry: 108, la: 30, kl: 0.0044, spin: .36, wedge: 1 },
  { n: 'Sand Wedge', s: 'SW', carry: 92, la: 34, kl: 0.0046, spin: .4, wedge: 1 },
  { n: 'Lob Wedge', s: 'LW', carry: 72, la: 40, kl: 0.0048, spin: .44, wedge: 1 },
  { n: 'Putter', s: 'Putter', putter: 1 },
];
const PUTTER = CLUBS.length - 1;
function flatCarry(club, V) {
  const la = club.la * Math.PI / 180; let vx = 0, vy = Math.cos(la) * V, vz = Math.sin(la) * V, y = 0, z = 0, spinF = 1; const dt = 1 / 60;
  for (let t = 0; t < 15; t += dt) {
    const sp = Math.hypot(vy, vz); const hs = Math.abs(vy) || 1e-6; const L = club.kl * spinF * sp * sp;
    const ay = -KD * sp * vy + L * (-vy * vz) / (hs * sp), az = -KD * sp * vz - G + L * hs / sp;
    vy += ay * dt; vz += az * dt; const nz = z + vz * dt; const ny = y + vy * dt;
    if (nz < 0 && vz < 0) { return y + (ny - y) * (z / (z - nz)); } y = ny; z = nz; spinF *= 1 - 0.08 * dt;
  }
  return y;
}
function speedFor(club, carryM) { let lo = 5, hi = 120; for (let i = 0; i < 26; i++) { const m = (lo + hi) / 2; if (flatCarry(club, m) < carryM) lo = m; else hi = m; } return (lo + hi) / 2; }

/* full shot simulation over real terrain; returns a time-stamped path and the result */
function simulate(o) {
  const pts = []; const p = { x: o.x, y: o.y, z: height(o.x, o.y) + (o.putt ? 0.02 : 0.03) }; let v; const dt = 1 / 120; let t = 0;
  const res = { pts, events: [], rest: null, holed: false, carry: null, trees: 0 };
  const pin = o.pin; const club = CLUBS[o.club];
  let phase = 'air', spinF = 1, rolling = false, firstBounce = true, frame = 0;
  if (o.putt) { v = { x: Math.sin(o.yaw) * o.V, y: Math.cos(o.yaw) * o.V, z: 0 }; rolling = true; phase = 'ground'; }
  else { const la = (club.la + (o.laAdj || 0)) * Math.PI / 180; v = { x: Math.cos(la) * Math.sin(o.yaw) * o.V, y: Math.cos(la) * Math.cos(o.yaw) * o.V, z: Math.sin(la) * o.V }; }
  const push = () => pts.push([p.x, p.y, p.z, t]);
  push();
  const trees = o.trees || [];
  while (t < 45) {
    frame++;
    if (!rolling) {
      const gz = height(p.x, p.y); const agl = p.z - gz;
      const wf = phase === 'air' ? Math.min(1, 0.45 + Math.max(0, agl) / 25) : 0.3;
      const rx = v.x - o.wind[0] * wf, ry = v.y - o.wind[1] * wf, rz = v.z; const sp = Math.hypot(rx, ry, rz) || 1e-6; const hs = Math.hypot(rx, ry) || 1e-6;
      let ax = -KD * sp * rx, ay = -KD * sp * ry, az = -KD * sp * rz - G;
      if (phase === 'air') {
        const L = club.kl * spinF * sp * sp; ax += L * (-rx * rz) / (hs * sp); ay += L * (-ry * rz) / (hs * sp); az += L * hs / sp;
        const side = (o.side || 0) * (sp / 40) * (sp / 40); ax += side * (ry / hs); ay += side * (-rx / hs);
        spinF *= 1 - 0.08 * dt;
      }
      v.x += ax * dt; v.y += ay * dt; v.z += az * dt; p.x += v.x * dt; p.y += v.y * dt; p.z += v.z * dt; t += dt;
      if (phase === 'air' && agl > 1) {
        for (const tr of trees) { if (tr.hit) continue; const d = Math.hypot(p.x - tr.x, p.y - tr.y); if (d < tr.r && agl > tr.h0 && agl < tr.h1) { tr.hit = 1; res.trees++; res.events.push('tree'); v.x *= -0.15 + (hash(frame, 3) - .5) * .3; v.y *= -0.15 + (hash(frame, 7) - .5) * .3; v.z *= 0.2; spinF = 0; } }
      }
      const h = height(p.x, p.y);
      if (p.z <= h) {
        const s = surfaceAt(p.x, p.y); const S = SURF[s];
        if (phase === 'air') { phase = 'ground'; res.carry = [p.x, p.y]; res.landSurf = s; }
        const gr = grad(p.x, p.y); const nl = Math.hypot(gr[0], gr[1], 1); const n = [-gr[0] / nl, -gr[1] / nl, 1 / nl];
        const vn = v.x * n[0] + v.y * n[1] + v.z * n[2];
        if (pin && s === 'green' && Math.hypot(p.x - pin[0], p.y - pin[1]) < 0.07 && Math.hypot(v.x, v.y) < 4) { res.holed = true; p.z = h - 0.05; push(); break; }
        if (-vn > 1.3) {
          let fr = S.f + (club.spin || 0) * (firstBounce ? 1.3 : 0.5) * (s === 'green' ? 1 : 0.6) * (o.lieSpin ?? 1);
          fr = Math.min(0.95, fr); firstBounce = false;
          const tx = v.x - vn * n[0], ty = v.y - vn * n[1], tz = v.z - vn * n[2];
          v.x = tx * (1 - fr) - vn * n[0] * S.e; v.y = ty * (1 - fr) - vn * n[1] * S.e; v.z = tz * (1 - fr) - vn * n[2] * S.e;
          p.z = h + 0.002;
        } else { rolling = true; v.z = 0; p.z = h; }
      }
    } else {
      const s = surfaceAt(p.x, p.y); const S = SURF[s]; const gr = grad(p.x, p.y);
      const gx = -G * 5 / 7 * gr[0], gy = -G * 5 / 7 * gr[1]; const sp = Math.hypot(v.x, v.y); const fr = S.mu * G;
      if (sp < fr * dt * 1.5 && Math.hypot(gx, gy) < fr) { v.x = v.y = 0; break; }
      let ax = gx, ay = gy; if (sp > 1e-6) { ax -= fr * v.x / sp; ay -= fr * v.y / sp; }
      const nvx = v.x + ax * dt, nvy = v.y + ay * dt;
      if (sp > 1e-6 && (nvx * v.x + nvy * v.y) < 0 && Math.hypot(gx, gy) < fr) { v.x = v.y = 0; break; }
      v.x = nvx; v.y = nvy; p.x += v.x * dt; p.y += v.y * dt; p.z = height(p.x, p.y); t += dt;
      if (pin) {
        const d = Math.hypot(p.x - pin[0], p.y - pin[1]);
        if (d < 0.075) { if (sp < 1.65) { res.holed = true; p.x = pin[0]; p.y = pin[1]; p.z -= 0.06; push(); break; } else if (!res.lip) { res.lip = 1; v.x *= 0.6; v.y *= 0.6; const ang = (hash(frame, 11) - .5) * 1.2; const c = Math.cos(ang), sn = Math.sin(ang); const vx = v.x * c - v.y * sn; v.y = v.x * sn + v.y * c; v.x = vx; } }
      }
      if (!res.carry) res.carry = [p.x, p.y];
    }
    if (frame % 2 === 0) push();
  }
  push(); res.rest = [p.x, p.y]; res.restSurf = res.holed ? 'green' : surfaceAt(p.x, p.y); res.time = t;
  return res;
}

/* ---------------- three.js scene ---------------- */
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 6000);
const V3 = (x, y, z) => new THREE.Vector3(x, z - ZB, -y); // game (x east, y north, z up) -> three
function resize() { const w = window.innerWidth, h = window.innerHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
window.addEventListener('resize', resize); resize();

const HAZE = new THREE.Color('#d9d3c4');
scene.fog = new THREE.Fog(HAZE, 500, 2900);
(function sky() {
  const c = document.createElement('canvas'); c.width = 4; c.height = 512; const g = c.getContext('2d');
  const gr = g.createLinearGradient(0, 0, 0, 512); gr.addColorStop(0, '#4f86c2'); gr.addColorStop(0.45, '#8fb6d9'); gr.addColorStop(0.62, '#d4dbe0'); gr.addColorStop(0.7, '#e8dcc6'); gr.addColorStop(1, '#d9d3c4');
  g.fillStyle = gr; g.fillRect(0, 0, 4, 512); scene.background = new THREE.CanvasTexture(c);
})();
scene.add(new THREE.HemisphereLight(0xdfeaf5, 0x8a7350, 0.75));
const sun = new THREE.DirectionalLight(0xfff1d6, 0.95); sun.position.set(-600, 520, 250); scene.add(sun);

function tileCanvas(size, base, specks, n, rmin, rmax, seed, blobs) {
  const c = document.createElement('canvas'); c.width = c.height = size; const g = c.getContext('2d'); const r = seeded(seed);
  g.fillStyle = base; g.fillRect(0, 0, size, size);
  const dot = (x, y, rad, col) => { g.fillStyle = col; for (const ox of [-size, 0, size]) for (const oy of [-size, 0, size]) { g.beginPath(); g.arc(x + ox, y + oy, rad, 0, 7); g.fill(); } };
  for (let i = 0; i < n; i++) { const x = r() * size, y = r() * size; g.globalAlpha = 0.25 + r() * 0.5; dot(x, y, rmin + r() * (rmax - rmin), specks[(r() * specks.length) | 0]); }
  if (blobs) for (let i = 0; i < blobs.n; i++) { const x = r() * size, y = r() * size, rad = blobs.r0 + r() * (blobs.r1 - blobs.r0); g.globalAlpha = 0.55 + r() * 0.35; dot(x + rad * .35, y + rad * .3, rad * 1.05, 'rgba(40,35,20,0.5)'); dot(x, y, rad, blobs.c[(r() * blobs.c.length) | 0]); }
  g.globalAlpha = 1; return c;
}
const TILES = {
  hill: tileCanvas(512, '#9a8c66', ['#857a55', '#b3a27a', '#6f6c4a'], 2600, 0.6, 2.4, 17, { n: 420, r0: 3, r1: 9, c: ['#6a7050', '#5c6445', '#77775a', '#566043'] }),
  native: tileCanvas(512, '#a99a6a', ['#c2ae7a', '#8f8458', '#9c9a66', '#b8a46f'], 3600, 0.6, 2.6, 7, { n: 170, r0: 3.5, r1: 10, c: ['#6c7150', '#5f6646', '#7b7c55', '#8a8458'] }),
  rough: tileCanvas(256, '#8f9255', ['#7c8348', '#a5a466', '#b39e6c', '#868c4c'], 2600, 0.5, 1.6, 3),
  fairway: tileCanvas(256, '#9cab58', ['#8fa04e', '#a9b768', '#b0ae6a'], 1500, 0.4, 1.2, 5),
  green: tileCanvas(256, '#7eac4f', ['#76a447', '#86b45a'], 1200, 0.4, 1, 9),
  sand: tileCanvas(256, '#e4d4ab', ['#d6c497', '#efe3c3', '#cdb98a'], 1600, 0.4, 1.3, 11),
  wash: tileCanvas(512, '#ab9469', ['#c6b285', '#8e7a52', '#9a8a5d'], 2600, 0.6, 2.4, 13, { n: 150, r0: 4, r1: 13, c: ['#5c6443', '#6b7149', '#4f5a3b', '#7a7a50'] }),
};

/* backdrop hills (inspired by the chaparral ridges around Happy Camp Canyon) */
const hills = (function () {
  const c = document.createElement('canvas'); c.width = 2048; c.height = 512; const g = c.getContext('2d');
  const layers = [{ base: 0.50, amp: 0.22, col: '#9aa4a8', f: 3 }, { base: 0.62, amp: 0.16, col: '#7f8a6e', f: 5 }, { base: 0.72, amp: 0.10, col: '#6b7452', f: 9 }];
  layers.forEach((L, li) => {
    g.fillStyle = L.col; g.beginPath(); g.moveTo(0, 512);
    for (let x = 0; x <= 2048; x += 4) { const u = x / 2048 * Math.PI * 2; const y = L.base - L.amp * (0.55 * (0.5 + 0.5 * Math.sin(u * L.f + li * 2.1)) + 0.3 * (0.5 + 0.5 * Math.sin(u * L.f * 2.7 + li)) + 0.15 * vnoise(x / 23 + li * 10, li)); g.lineTo(x, y * 512); }
    g.lineTo(2048, 512); g.closePath(); g.fill();
  });
  const tex = new THREE.CanvasTexture(c); tex.wrapS = THREE.RepeatWrapping;
  const m = new THREE.Mesh(new THREE.CylinderGeometry(2400, 2400, 700, 64, 1, true), new THREE.MeshBasicMaterial({ map: tex, side: THREE.BackSide, transparent: true, fog: false, depthWrite: false }));
  m.renderOrder = -1; scene.add(m); return m;
})();

/* far terrain covering the whole canyon */
(function farTerrain() {
  const step = 20; const nx = Math.round((E.X1 - E.X0) / step) + 1, ny = Math.round((E.Y1 - E.Y0) / step) + 1;
  const pos = new Float32Array(nx * ny * 3), uv = new Float32Array(nx * ny * 2); const idx = [];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const x = E.X0 + i * step, y = E.Y0 + j * step; const k = j * nx + i; pos[k * 3] = x; pos[k * 3 + 1] = baseH(x, y) - ZB - 0.9; pos[k * 3 + 2] = -y; uv[k * 2] = x / 80; uv[k * 2 + 1] = y / 80; }
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) { const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1; idx.push(a, b, c, b, d, c); }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.setIndex(idx); geo.computeVertexNormals();
  const tex = new THREE.CanvasTexture(TILES.hill); tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.anisotropy = 4;
  scene.add(new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ map: tex })));
})();

/* ---------------- per-hole build ---------------- */
let holeGroup = null, cur = null;
function placeTrees(bb, hole) {
  const r = seeded(hole.n * 977 + 13); const trees = []; const shrubs = [];
  const area = (bb.x1 - bb.x0) * (bb.y1 - bb.y0); const tries = Math.min(9000, area / 25);
  const tee = hole.line[0], gc = hole.green.c;
  for (let i = 0; i < tries; i++) {
    const x = lerp(bb.x0, bb.x1, r()), y = lerp(bb.y0, bb.y1, r()); const s = surfaceAt(x, y);
    if (s !== 'native' && s !== 'hazard' && s !== 'ob') continue;
    if (dist2([x, y], tee) < 25 || dist2([x, y], gc) < hole.green.rad + 14) continue;
    let near = 1e9; for (const h of holes) if (inBB(h.rbb, x, y)) near = Math.min(near, lineDist(x, y, h.corr).d - h.hw);
    const k = r();
    if (s === 'hazard' ? k < 0.10 : k < (near < 14 ? 0.004 : 0.016)) { const sc = 0.8 + r() * 0.7; trees.push({ x, y, r: 4.2 * sc, h0: 1.6 * sc, h1: 9 * sc, sc, rot: r() * 6.28, kind: s === 'hazard' && r() < 0.5 ? 1 : 0 }); }
    else if (near > 4 && k < 0.30) shrubs.push({ x, y, sc: 0.6 + r() * 1.1, rot: r() * 6.28 });
  }
  return { trees, shrubs };
}
function paintHole(hole, bb, flora) {
  const W = bb.x1 - bb.x0, Hh = bb.y1 - bb.y0; const ppm = Math.min(4, 2048 / Math.max(W, Hh));
  const cw = Math.ceil(W * ppm), ch = Math.ceil(Hh * ppm);
  const mk = () => { const c = document.createElement('canvas'); c.width = cw; c.height = ch; return c; };
  const cv = mk(); const g = cv.getContext('2d');
  const X = x => (x - bb.x0) * ppm, Y = y => (bb.y1 - y) * ppm;
  const pat = (ctx, tile, meters) => { const p = ctx.createPattern(tile, 'repeat'); if (p.setTransform && window.DOMMatrix) p.setTransform(new DOMMatrix().translate(-bb.x0 * ppm % tile.width, 0).scale(meters * ppm / tile.width)); return p; };
  const path = (ctx, poly) => { ctx.beginPath(); poly.forEach((p, i) => i ? ctx.lineTo(X(p[0]), Y(p[1])) : ctx.moveTo(X(p[0]), Y(p[1]))); ctx.closePath(); };
  const lineP = (ctx, line) => { ctx.beginPath(); line.forEach((p, i) => i ? ctx.lineTo(X(p[0]), Y(p[1])) : ctx.moveTo(X(p[0]), Y(p[1]))); };
  const vis = (b) => !(b.x1 < bb.x0 || b.x0 > bb.x1 || b.y1 < bb.y0 || b.y0 > bb.y1);
  g.fillStyle = pat(g, TILES.native, 80); g.fillRect(0, 0, cw, ch);
  // out of bounds: a touch darker
  g.save(); g.fillStyle = 'rgba(70,60,40,0.18)'; g.fillRect(0, 0, cw, ch); g.globalCompositeOperation = 'destination-out'; path(g, course); g.fill(); g.restore();
  // rough bands + mapped rough
  g.strokeStyle = pat(g, TILES.rough, 28); g.lineCap = g.lineJoin = 'round';
  for (const h of holes) if (vis(h.rbb)) { lineP(g, h.corr); g.lineWidth = (h.hw + 10) * 2 * ppm; g.stroke(); }
  g.fillStyle = pat(g, TILES.rough, 28);
  for (const gg of greens) if (vis(gg.bbW)) { g.beginPath(); g.arc(X(gg.c[0]), Y(gg.c[1]), (gg.rad + 12) * ppm, 0, 7); g.fill(); }
  for (const r of roughs) if (vis(r.bb)) { path(g, r.poly); g.fill(); }
  // fairways layer with mowing stripes
  const fl = mk(); const f = fl.getContext('2d'); f.lineCap = f.lineJoin = 'round';
  f.strokeStyle = f.fillStyle = pat(f, TILES.fairway, 24);
  for (const h of holes) if (vis(h.cbb)) { lineP(f, h.corr); f.lineWidth = h.hw * 2 * ppm; f.stroke(); }
  for (const fw of fairways) if (vis(fw.bb)) { path(f, fw.poly); f.fill(); }
  for (const t of teeBoxes) if (inBB(bb, t.c[0], t.c[1])) { f.save(); f.translate(X(t.c[0]), Y(t.c[1])); f.rotate(Math.atan2(t.dx, t.dy)); f.fillStyle = '#93ad58'; f.fillRect(-t.hw * ppm, -t.hl * ppm, t.hw * 2 * ppm, t.hl * 2 * ppm); f.restore(); }
  f.globalCompositeOperation = 'source-atop';
  const ang = Math.atan2(hole.green.c[0] - hole.line[0][0], hole.green.c[1] - hole.line[0][1]);
  f.save(); f.translate(cw / 2, ch / 2); f.rotate(ang); const big = Math.hypot(cw, ch);
  for (let k = -big; k < big; k += 11 * ppm) { f.fillStyle = ((k / (11 * ppm)) | 0) % 2 ? 'rgba(255,255,220,0.07)' : 'rgba(20,40,0,0.06)'; f.fillRect(-big, k, big * 2, 11 * ppm); }
  f.restore();
  g.drawImage(fl, 0, 0);
  // barrancas
  g.fillStyle = pat(g, TILES.wash, 70);
  for (const w of water) if (vis(w.bb)) { path(g, w.poly); g.fill(); g.strokeStyle = 'rgba(90,80,50,0.35)'; g.lineWidth = 2 * ppm; g.stroke(); }
  // cart paths
  g.strokeStyle = '#cbbfa2'; g.lineWidth = 2.4 * ppm; for (const k of D.paths) { lineP(g, k); g.stroke(); }
  // tree and shrub shadows (sun from the west)
  for (const t of flora.trees) { const rr = t.r * ppm; const gr = g.createRadialGradient(X(t.x + 2.5 * t.sc), Y(t.y - 0.6), 0, X(t.x + 2.5 * t.sc), Y(t.y - 0.6), rr * 1.1); gr.addColorStop(0, 'rgba(30,28,15,0.45)'); gr.addColorStop(1, 'rgba(30,28,15,0)'); g.fillStyle = gr; g.beginPath(); g.arc(X(t.x + 2.5 * t.sc), Y(t.y - 0.6), rr * 1.1, 0, 7); g.fill(); }
  // bunkers
  for (const b of bunkers) if (vis(b.bb)) { path(g, b.poly); g.strokeStyle = '#6f7046'; g.lineWidth = 1.4 * ppm; g.stroke(); g.fillStyle = pat(g, TILES.sand, 20); g.fill(); g.strokeStyle = 'rgba(120,100,60,0.35)'; g.lineWidth = 0.6 * ppm; g.stroke(); }
  // greens with fringe collar
  for (const gg of greens) if (vis(gg.bbW)) {
    path(g, gg.poly); g.strokeStyle = '#87a24c'; g.lineWidth = 4.4 * ppm; g.stroke();
    g.fillStyle = pat(g, TILES.green, 16); g.fill();
    g.save(); path(g, gg.poly); g.clip(); g.translate(X(gg.c[0]), Y(gg.c[1])); g.rotate(ang + 0.6);
    for (let k = -60 * ppm; k < 60 * ppm; k += 4 * ppm) { g.fillStyle = ((k / (4 * ppm)) | 0) % 2 ? 'rgba(255,255,230,0.06)' : 'rgba(0,30,0,0.05)'; g.fillRect(-80 * ppm, k, 160 * ppm, 4 * ppm); }
    g.restore();
  }
  const tex = new THREE.CanvasTexture(cv); tex.anisotropy = renderer.capabilities.getMaxAnisotropy ? Math.min(8, renderer.capabilities.getMaxAnisotropy()) : 4;
  return { tex, ppm, canvas: cv };
}
function buildHole(hi, extra) {
  const hole = holes[hi];
  const pts = hole.line.concat([hole.green.c]); if (extra) pts.push(extra);
  const bb = bboxOf(pts, 115); bb.x0 = Math.max(bb.x0, E.X0 + 1); bb.x1 = Math.min(bb.x1, E.X1 - 1); bb.y0 = Math.max(bb.y0, E.Y0 + 1); bb.y1 = Math.min(bb.y1, E.Y1 - 1);
  if (holeGroup) { scene.remove(holeGroup); holeGroup.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) { if (o.material.map) o.material.map.dispose(); o.material.dispose(); } }); }
  holeGroup = new THREE.Group(); scene.add(holeGroup);
  const flora = placeTrees(bb, hole);
  const paint = paintHole(hole, bb, flora);
  const step = 3; const nx = Math.ceil((bb.x1 - bb.x0) / step) + 1, ny = Math.ceil((bb.y1 - bb.y0) / step) + 1;
  const pos = new Float32Array(nx * ny * 3), uv = new Float32Array(nx * ny * 2);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const x = Math.min(bb.x1, bb.x0 + i * step), y = Math.min(bb.y1, bb.y0 + j * step); const k = j * nx + i; pos[k * 3] = x; pos[k * 3 + 1] = height(x, y) - ZB; pos[k * 3 + 2] = -y; uv[k * 2] = (x - bb.x0) / (bb.x1 - bb.x0); uv[k * 2 + 1] = (y - bb.y0) / (bb.y1 - bb.y0); }
  const idx = new Uint32Array((nx - 1) * (ny - 1) * 6); let q = 0;
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) { const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1; idx[q++] = a; idx[q++] = b; idx[q++] = c; idx[q++] = b; idx[q++] = d; idx[q++] = c; }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.setIndex(new THREE.BufferAttribute(idx, 1)); geo.computeVertexNormals();
  const terrain = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ map: paint.tex })); holeGroup.add(terrain);
  // trees: rounded oak canopies and paler sycamores in the barrancas
  const canopyGeo = new THREE.IcosahedronGeometry(1, 1); const trunkGeo = new THREE.CylinderGeometry(0.18, 0.28, 1, 6);
  const nT = flora.trees.length;
  const canopy = new THREE.InstancedMesh(canopyGeo, new THREE.MeshPhongMaterial({ color: 0xffffff, flatShading: true, shininess: 0, specular: 0x000000 }), nT * 3);
  const trunks = new THREE.InstancedMesh(trunkGeo, new THREE.MeshLambertMaterial({ color: 0x5b4a36 }), Math.max(1, nT));
  const m4 = new THREE.Matrix4(), qn = new THREE.Quaternion(), sc = new THREE.Vector3(), col = new THREE.Color(); const rr = seeded(hole.n * 31);
  flora.trees.forEach((t, i) => {
    const gz = height(t.x, t.y) - ZB; const H = t.h1 * 0.75;
    m4.compose(new THREE.Vector3(t.x, gz + H * 0.35, -t.y), qn.setFromAxisAngle(new THREE.Vector3(0, 1, 0), t.rot), sc.set(t.sc, H * 0.7, t.sc)); trunks.setMatrixAt(i, m4);
    for (let k = 0; k < 3; k++) {
      const ox = (rr() - .5) * t.r * 0.9, oz = (rr() - .5) * t.r * 0.9, rad = t.r * (0.55 + rr() * 0.35);
      m4.compose(new THREE.Vector3(t.x + ox, gz + H * 0.62 + rr() * H * 0.3, -t.y + oz), qn.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rr() * 6), sc.set(rad, rad * 0.72, rad));
      canopy.setMatrixAt(i * 3 + k, m4); col.set(t.kind ? '#7f8a52' : (rr() < .5 ? '#4f5c33' : '#5b6638')); col.offsetHSL(0, 0, (rr() - .5) * 0.06); canopy.setColorAt(i * 3 + k, col);
    }
  });
  if (nT) { holeGroup.add(canopy); holeGroup.add(trunks); }
  const shrubGeo = new THREE.IcosahedronGeometry(1, 0);
  const shrubs = new THREE.InstancedMesh(shrubGeo, new THREE.MeshPhongMaterial({ color: 0xffffff, flatShading: true, shininess: 0, specular: 0x000000 }), Math.max(1, flora.shrubs.length));
  flora.shrubs.forEach((s, i) => { const gz = height(s.x, s.y) - ZB; m4.compose(new THREE.Vector3(s.x, gz + 0.3 * s.sc, -s.y), qn.setFromAxisAngle(new THREE.Vector3(0, 1, 0), s.rot), sc.set(s.sc * 1.3, s.sc * 0.75, s.sc * 1.1)); shrubs.setMatrixAt(i, m4); col.set(rr() < .5 ? '#6d7350' : '#7f7b55'); col.offsetHSL(0, 0, (rr() - .5) * 0.08); shrubs.setColorAt(i, col); });
  if (flora.shrubs.length) holeGroup.add(shrubs);
  // flag
  const pz = height(hole.pin[0], hole.pin[1]);
  const flag = new THREE.Group(); flag.position.copy(V3(hole.pin[0], hole.pin[1], pz));
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 2.3, 6), new THREE.MeshLambertMaterial({ color: 0xf4f1e8 })); pole.position.y = 1.15; flag.add(pole);
  const cloth = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.42), new THREE.MeshLambertMaterial({ color: 0xe0612f, side: THREE.DoubleSide })); cloth.position.set(0.31, 2.05, 0); flag.add(cloth);
  const cup = new THREE.Mesh(new THREE.CircleGeometry(0.075, 20), new THREE.MeshBasicMaterial({ color: 0x1b1b14 })); cup.rotation.x = -Math.PI / 2; cup.position.y = 0.02; flag.add(cup);
  holeGroup.add(flag);
  cur = { hole, hi, bb, terrain, flora, flag, cloth, paint };
}

/* ---------------- ball, markers ---------------- */
const ball = new THREE.Mesh(new THREE.SphereGeometry(0.06, 16, 12), new THREE.MeshLambertMaterial({ color: 0xffffff, emissive: 0x333333 })); scene.add(ball);
const ballShadow = new THREE.Mesh(new THREE.CircleGeometry(0.09, 16), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.35, depthWrite: false })); ballShadow.rotation.x = -Math.PI / 2; scene.add(ballShadow);
const aimRing = new THREE.Mesh(new THREE.RingGeometry(1.5, 2.1, 40), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.85, depthTest: false })); aimRing.rotation.x = -Math.PI / 2; aimRing.renderOrder = 5; scene.add(aimRing);
const arcGeo = new THREE.BufferGeometry(); arcGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3 * 400), 3));
const arcLine = new THREE.Line(arcGeo, new THREE.LineDashedMaterial({ color: 0xffffff, dashSize: 2.2, gapSize: 1.6, transparent: true, opacity: 0.7, depthTest: false })); arcLine.renderOrder = 4; arcLine.frustumCulled = false; scene.add(arcLine);
const traceGeo = new THREE.BufferGeometry(); traceGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3 * 6000), 3));
const trace = new THREE.Line(traceGeo, new THREE.LineBasicMaterial({ color: 0xfff6dc, transparent: true, opacity: 0.85 })); trace.frustumCulled = false; scene.add(trace);
let slopeLines = null;
function showSlopes(on) {
  if (slopeLines) { scene.remove(slopeLines); slopeLines.geometry.dispose(); slopeLines = null; }
  if (!on) return;
  const g = cur.hole.green; const verts = [], cols = []; const step = 1.6;
  for (let x = g.bb.x0 - 3; x <= g.bb.x1 + 3; x += step) for (let y = g.bb.y0 - 3; y <= g.bb.y1 + 3; y += step) {
    if (edgeDist(x, y, g.poly) > 2.5 && !pip(x, y, g.poly)) continue;
    const gr = grad(x, y); const sl = Math.hypot(gr[0], gr[1]); if (sl < 0.002) continue;
    const L = clamp(sl * 25, 0.25, 1.1); const dx = -gr[0] / sl * L, dy = -gr[1] / sl * L; const z0 = height(x, y) + 0.04, z1 = height(x + dx, y + dy) + 0.04;
    const c = new THREE.Color().setHSL(clamp(0.33 - sl * 6, 0, 0.33), 0.9, 0.62);
    verts.push(x, z0 - ZB, -y, x + dx, z1 - ZB, -(y + dy)); cols.push(c.r, c.g, c.b, c.r, c.g, c.b);
    const hx = x + dx, hy = y + dy; const bx = -dx * 0.35, by = -dy * 0.35; const lx = -by * 0.6, ly = bx * 0.6;
    verts.push(hx, z1 - ZB, -hy, hx + bx + lx, z1 - ZB, -(hy + by + ly), hx, z1 - ZB, -hy, hx + bx - lx, z1 - ZB, -(hy + by - ly)); for (let k = 0; k < 4; k++) cols.push(c.r, c.g, c.b);
  }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3)); geo.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
  slopeLines = new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.85 })); scene.add(slopeLines);
}

/* ---------------- game state ---------------- */
const $ = id => document.getElementById(id);
const S = { mode: 'menu', hi: 0, ball: null, prev: null, strokes: 0, scores: Array(18).fill(null), club: 0, yaw: 0, puttRange: 20, wind: [0, 0], windMph: 0, lie: 'tee', meter: null, play: null, history: [], round: false };
const PUTT_RANGES = [10, 20, 35, 50, 70, 100];
function save() { try { localStorage.setItem('rc_golf', JSON.stringify({ scores: S.scores, hi: S.hi })); } catch (e) { } }
function load() { try { const d = JSON.parse(localStorage.getItem('rc_golf') || 'null'); if (d && d.scores) { S.scores = d.scores; } } catch (e) { } }
load();

function toast(msg, ms = 1800, big) { const t = $('toast'); t.textContent = msg; t.className = big ? 'show big' : 'show'; clearTimeout(toast.h); toast.h = setTimeout(() => t.className = '', ms); }
function yds(m) { return Math.round(m * M2Y); }
function feet(m) { return Math.round(m * 3.281); }
function distToPin() { return dist2(S.ball, cur.hole.pin); }
function playsLike() {
  const d = distToPin(); const dz = height(cur.hole.pin[0], cur.hole.pin[1]) - height(S.ball[0], S.ball[1]);
  const dir = [(cur.hole.pin[0] - S.ball[0]) / d, (cur.hole.pin[1] - S.ball[1]) / d]; const along = (S.wind[0] * dir[0] + S.wind[1] * dir[1]) * 2.237;
  return Math.max(1, d * (1 - 0.007 * along) + dz * 0.95);
}
function lieFactor(ci) { const s = S.lie; if (s === 'bunker') return CLUBS[ci].wedge ? 0.86 : 0.62; return SURF[s] ? SURF[s].lie : 1; }
function autoClub() {
  if (S.lie === 'green' || (S.lie === 'fringe' && distToPin() < 18)) return PUTTER;
  const target = playsLike(); const need = target - Math.min(14, target * 0.06);
  let pick = CLUBS.length - 2;
  for (let i = CLUBS.length - 2; i >= 0; i--) { const c = CLUBS[i].carry / M2Y * lieFactor(i); pick = i; if (c >= need) break; }
  if (pick === 0 && S.lie !== 'tee') pick = 1;
  return pick;
}
function aimPointFor(ci) {
  const h = cur.hole; const d = distToPin();
  if (ci === PUTTER) return h.pin;
  const reach = CLUBS[ci].carry / M2Y * lieFactor(ci) * 1.06;
  if (reach >= d - 5) return h.pin;
  const { s } = lineDist(S.ball[0], S.ball[1], h.line); const L = h.len;
  for (let t = s; t <= L; t += 2) { const p = pointAt(h.line, t); if (dist2([p[0], p[1]], S.ball) >= reach) return [p[0], p[1]]; }
  return h.pin;
}
function setAimTo(pt) { S.yaw = Math.atan2(pt[0] - S.ball[0], pt[1] - S.ball[1]); }
function pickPuttRange() { const f = distToPin() * 3.281 * 1.2; S.puttRange = PUTT_RANGES.find(r => r >= f) || 100; }

function startHole(hi, opts = {}) {
  S.hi = hi; $('loading').classList.add('show');
  setTimeout(() => {
    buildHole(hi);
    const h = cur.hole; S.ball = [h.line[0][0], h.line[0][1]]; S.prev = null; S.strokes = 0; S.lie = 'tee'; S.history = [];
    const r = seeded(hi * 7919 + 3); const mph = 2 + Math.round(r() * 11); const dirFrom = (230 + r() * 90) * Math.PI / 180; // mostly westerly afternoon breeze
    S.windMph = mph; const ms = mph / 2.237; S.wind = [-Math.sin(dirFrom) * ms, -Math.cos(dirFrom) * ms];
    $('loading').classList.remove('show'); $('menu').classList.remove('show');
    prepShot(); updateHUD();
    if (!opts.noFly) flyover(); else S.mode = 'aim';
  }, 30);
}
function prepShot() {
  S.lie = surfaceAt(S.ball[0], S.ball[1]); if (S.lie === 'ob' || S.lie === 'hazard') S.lie = 'rough';
  if (S.strokes === 0) S.lie = 'tee';
  S.club = autoClub(); if (S.club === PUTTER) pickPuttRange(); setAimTo(aimPointFor(S.club));
  S.mode = 'aim'; S.meter = null; updateMeter(); aimRing.visible = arcLine.visible = true; $('swingBtn').textContent = S.club === PUTTER ? 'Putt' : 'Swing'; showSlopes(S.lie === 'green' || S.club === PUTTER);
  updateAim(); updateHUD(); placeBall(S.ball, 0); trace.geometry.setDrawRange(0, 0);
}
function placeBall(p, zoff) { const z = (p.length > 2 ? p[2] : height(p[0], p[1]) + 0.06) + (zoff || 0); ball.position.copy(V3(p[0], p[1], z)); const gz = height(p[0], p[1]); ballShadow.position.copy(V3(p[0] + 0.02, p[1], gz + 0.03)); }

/* predicted path for the aim arc */
function shotParams(power, acc) {
  const ci = S.club; const club = CLUBS[ci];
  if (club.putter) { const d = power * S.puttRange / 3.281; return { putt: true, V: Math.sqrt(2 * SURF.green.mu * G * d), yaw: S.yaw + acc * 0.035, club: ci }; }
  const lf = lieFactor(ci); let carry = club.carry / M2Y * power * lf;
  let side = 0, yawErr = 0, laAdj = 0;
  if (Math.abs(acc) > 0.12) { const e = clamp(acc, -1, 1); side = e * (ci < 4 ? 5.5 : 3.6); yawErr = e * 0.03; }
  if (S.lie === 'native') { const r = Math.random(); side += (r - .5) * 3; carry *= 0.92 + Math.random() * 0.1; }
  if (S.lie === 'rough') { carry *= 0.97 + Math.random() * 0.05; }
  if (S.lie === 'bunker' && !club.wedge) laAdj = -3;
  const V = speedFor(club, Math.max(4, carry));
  return { putt: false, V, yaw: S.yaw + yawErr, side, club: ci, laAdj, lieSpin: S.lie === 'rough' || S.lie === 'native' ? 0.45 : 1 };
}
let aimTimer = 0;
function updateAim() {
  clearTimeout(aimTimer);
  aimTimer = setTimeout(() => {
    const prm = shotParams(1, 0); const res = simulate({ x: S.ball[0], y: S.ball[1], ...prm, wind: [0, 0], pin: null });
    const arr = arcGeo.attributes.position.array; let n = 0;
    const end = res.carry || res.rest; let stop = res.pts.length;
    if (!prm.putt) { for (let i = 0; i < res.pts.length; i++) { const p = res.pts[i]; if (Math.hypot(p[0] - end[0], p[1] - end[1]) < 0.5 && i > 2) { stop = i + 1; break; } } }
    const stride = Math.max(1, Math.ceil(stop / 380));
    for (let i = 0; i < stop && n < 399; i += stride) { const p = res.pts[i]; const v = V3(p[0], p[1], p[2] + 0.05); arr[n * 3] = v.x; arr[n * 3 + 1] = v.y; arr[n * 3 + 2] = v.z; n++; }
    arcGeo.setDrawRange(0, n); arcGeo.attributes.position.needsUpdate = true; arcLine.computeLineDistances();
    const ring = prm.putt ? res.rest : end; aimRing.position.copy(V3(ring[0], ring[1], height(ring[0], ring[1]) + 0.12));
    const sc = prm.putt ? 0.18 : clamp(dist2(ring, S.ball) / 60, 0.6, 3); aimRing.scale.set(sc, sc, sc);
    S.aimLand = ring; S.aimDist = dist2(ring, S.ball); updateHUD();
  }, 40);
}

/* ---------------- swing meter ---------------- */
const ACC_MIN = -0.14;
function startSwing() {
  if (S.mode !== 'aim') return;
  S.history.push({ ball: S.ball.slice(), strokes: S.strokes, lie: S.lie });
  S.mode = 'meter'; S.meter = { phase: 'up', pos: 0, power: 0, t0: performance.now() }; $('swingBtn').textContent = 'Tap to set power'; updateMeter();
}
function meterTap() {
  const m = S.meter; if (!m) return;
  if (m.phase === 'up') { m.power = clamp(m.pos, 0.02, 1); m.phase = 'down'; $('swingBtn').textContent = 'Tap on the line'; }
  else if (m.phase === 'down') { m.phase = 'done'; fire(m.power, m.pos); }
}
function meterTick(dt) {
  const m = S.meter; if (!m) return;
  if (m.phase === 'up') { m.pos += dt / 1.05; if (m.pos >= 1) { m.pos = 1; m.power = 1; m.phase = 'down'; $('swingBtn').textContent = 'Tap on the line'; } }
  else if (m.phase === 'down') { m.pos -= dt * 1.25; if (m.pos <= ACC_MIN) { m.pos = ACC_MIN; m.phase = 'done'; fire(m.power, ACC_MIN); } }
  updateMeter();
}
function updateMeter() {
  const m = S.meter; const el = $('meterMark'), fill = $('meterFill'), pw = $('meterPow');
  const toPct = v => (v - ACC_MIN) / (1 - ACC_MIN) * 100;
  if (!m) { el.style.left = toPct(0) + '%'; fill.style.width = '0%'; pw.style.display = 'none'; return; }
  el.style.left = toPct(m.pos) + '%';
  if (m.phase === 'up') { fill.style.left = toPct(0) + '%'; fill.style.width = (toPct(m.pos) - toPct(0)) + '%'; pw.style.display = 'none'; }
  else { fill.style.left = toPct(0) + '%'; fill.style.width = (toPct(m.power) - toPct(0)) + '%'; pw.style.display = 'block'; pw.style.left = toPct(m.power) + '%'; }
}
function fire(power, accPos) {
  if (S.mode !== 'meter') return;
  // accuracy: 0 is perfect; positive = early (fade/slice right), negative = late (draw/hook left)
  const perfect = 0.022; let acc = 0; let label = 'Perfect';
  if (Math.abs(accPos) > perfect) { acc = clamp(accPos / 0.11, -1, 1); const a = Math.abs(acc); label = acc > 0 ? (a < .35 ? 'Slight fade' : a < .7 ? 'Fade' : 'Slice') : (a < .35 ? 'Slight draw' : a < .7 ? 'Draw' : 'Hook'); if (accPos <= ACC_MIN) label = 'Snap hook'; }
  const putt = S.club === PUTTER;
  if (putt) label = Math.abs(acc) < 0.12 ? 'Pure stroke' : acc > 0 ? 'Pushed' : 'Pulled';
  const accEff = Math.abs(acc) < 0.12 ? 0 : acc;
  const prm = shotParams(power, accEff);
  if (!putt) toast(`${Math.round(power * 100)}% · ${label}`, 1400);
  else toast(`${Math.round(power * S.puttRange)} ft putt · ${label}`, 1400);
  S.strokes++; S.prev = S.ball.slice();
  const res = simulate({ x: S.ball[0], y: S.ball[1], ...prm, wind: putt ? [0, 0] : S.wind, pin: cur.hole.pin, trees: cur.flora.trees.map(t => ({ ...t, hit: 0 })) });
  const lp = res.carry ? res.pts.find(q => Math.abs(q[0] - res.carry[0]) < 1e-6 && Math.abs(q[1] - res.carry[1]) < 1e-6) : null;
  S.play = { res, t: 0, putt, landT: lp ? lp[3] : res.time, origin: S.ball.slice(), dir: [Math.sin(S.yaw), Math.cos(S.yaw)] };
  S.mode = 'play'; $('swingBtn').textContent = 'Tap to skip'; S.meter = null; updateMeter(); aimRing.visible = false; arcLine.visible = false; showSlopes(false);
}
function finishShot(P) {
  P = P || S.play; const res = P.res; const h = cur.hole; let msg = null, big = false;
  if (res.events.includes('tree')) msg = 'Clipped a tree!';
  if (res.holed) {
    const diff = S.strokes - h.par; const names = { '-3': 'Albatross!', '-2': 'Eagle!', '-1': 'Birdie!', '0': 'Par', '1': 'Bogey', '2': 'Double bogey' };
    const nm = S.strokes === 1 ? 'Hole in one!' : (names[diff] || `${S.strokes} strokes`); S.scores[S.hi] = S.strokes; save();
    toast(nm, 2600, true); S.mode = 'holed'; $('swingBtn').textContent = 'Holed'; updateHUD(); setTimeout(showHoleDone, 1600); return;
  }
  let newBall = res.rest.slice();
  if (res.restSurf === 'ob') { S.strokes++; newBall = P.origin.slice(); msg = 'Out of bounds. Stroke and distance (+1)'; }
  else if (res.restSurf === 'hazard') {
    S.strokes++; let drop = null; const pts = res.pts;
    for (let i = pts.length - 1; i >= 0; i--) { const p = pts[i]; if (surfaceAt(p[0], p[1]) !== 'hazard' && p[2] - height(p[0], p[1]) < 3) { drop = [p[0], p[1]]; break; } }
    if (!drop) drop = P.origin.slice();
    const back = [P.origin[0] - drop[0], P.origin[1] - drop[1]]; const bl = Math.hypot(back[0], back[1]) || 1;
    for (let k = 0; k < 20 && surfaceAt(drop[0], drop[1]) === 'hazard'; k++) { drop[0] += back[0] / bl * 2; drop[1] += back[1] / bl * 2; }
    newBall = drop; msg = 'In the barranca. Penalty drop (+1)';
  }
  if (S.strokes >= h.par + 5) { S.scores[S.hi] = h.par + 5; save(); toast('Picked up', 1800, true); S.mode = 'holed'; setTimeout(showHoleDone, 1400); return; }
  S.ball = newBall;
  if (!inBB({ x0: cur.bb.x0 + 25, x1: cur.bb.x1 - 25, y0: cur.bb.y0 + 25, y1: cur.bb.y1 - 25 }, S.ball[0], S.ball[1])) buildHole(S.hi, S.ball);
  if (msg) toast(msg, 2400);
  else { const s = surfaceAt(S.ball[0], S.ball[1]); const d = distToPin(); if (s === 'green' && d < 0.9 && S.lie !== 'green') toast('Tap-in range'); }
  aimRing.visible = true; arcLine.visible = true;
  prepShot();
}
function mulligan() {
  if (S.mode !== 'aim' || !S.history.length) { toast('Nothing to redo yet'); return; }
  const h = S.history.pop(); S.ball = h.ball; S.strokes = h.strokes; prepShot(); S.lie = h.lie; updateHUD(); toast('Mulligan: shot replayed');
}

/* ---------------- camera ---------------- */
const camPos = new THREE.Vector3(), camLook = new THREE.Vector3(); let camInit = false;
function aimCam(target) {
  const b = S.ball; const d = [Math.sin(S.yaw), Math.cos(S.yaw)]; const putt = S.club === PUTTER;
  const back = putt ? 3.2 : 6.5, up = putt ? 1.5 : 2.4;
  const cx = b[0] - d[0] * back, cy = b[1] - d[1] * back; const cz = Math.max(height(cx, cy) + 1.2, height(b[0], b[1]) + up);
  const look = putt ? [b[0] + d[0] * Math.max(4, Math.min(distToPin(), 14)), b[1] + d[1] * Math.max(4, Math.min(distToPin(), 14))] : [b[0] + d[0] * 60, b[1] + d[1] * 60];
  const lz = putt ? height(look[0], look[1]) - 0.4 : height(b[0], b[1]) - 4.2 + (height(look[0], look[1]) - height(b[0], b[1])) * 0.6;
  target.pos.copy(V3(cx, cy, cz)); target.look.copy(V3(look[0], look[1], lz));
}
const camTarget = { pos: new THREE.Vector3(), look: new THREE.Vector3() };
function updateCamera(dt) {
  let k = 1 - Math.pow(0.0015, dt);
  if (S.mode === 'aim' || S.mode === 'meter') aimCam(camTarget);
  else if (S.mode === 'play' && S.play) {
    const res = S.play.res; const p = ball.position; const t = S.play.t; const putt = S.play.putt;
    const land = res.carry || res.rest; const dir = S.play.dir;
    if (putt) { aimCam(camTarget); camTarget.look.lerp(p, 0.7); k = 1 - Math.pow(0.05, dt); }
    else {
      const landT = (res.pts.find(q => q[0] === land[0] && q[1] === land[1]) || res.pts[res.pts.length - 1])[3];
      const frac = landT ? t / landT : 1;
      if (frac < 0.5) { camTarget.pos.set(p.x - dir[0] * 12, p.y + 4.5, p.z + dir[1] * 12); camTarget.look.copy(p); k = 1 - Math.pow(0.02, dt); }
      else {
        const side = [dir[1], -dir[0]]; const lx = land[0] + side[0] * 22 + dir[0] * 16, ly = land[1] + side[1] * 22 + dir[1] * 16;
        camTarget.pos.copy(V3(lx, ly, Math.max(height(lx, ly), height(land[0], land[1])) + 7)); camTarget.look.copy(p); k = 1 - Math.pow(0.08, dt);
      }
    }
  } else if (S.mode === 'map') { k = 1 - Math.pow(0.001, dt); }
  else if (S.mode === 'holed') { camTarget.look.copy(cur.flag.position); }
  if (!camInit) { camPos.copy(camTarget.pos); camLook.copy(camTarget.look); camInit = true; }
  if (S.mode !== 'fly') { camPos.lerp(camTarget.pos, k); camLook.lerp(camTarget.look, Math.min(1, k * 1.4)); }
  camera.position.copy(camPos); camera.lookAt(camLook);
  hills.position.set(camera.position.x, 255 - ZB + 110, camera.position.z);
}
let fly = null;
function flyover() {
  const h = cur.hole; S.mode = 'fly'; const L = h.len; fly = { t: 0, dur: clamp(L / 70, 3.2, 8.5) };
  $('flyCard').innerHTML = `<b>Hole ${h.n}</b><span>Par ${h.par} · ${yds(L)} yds · Hcp ${h.hcp}</span><small>Tap to skip</small>`; $('flyCard').classList.add('show'); document.body.classList.add('flying');
}
function flyTick(dt) {
  const h = cur.hole; fly.t += dt; const u = clamp(fly.t / fly.dur, 0, 1); const e = u * u * (3 - 2 * u); const L = h.len;
  const s = e * L * 0.92; const p = pointAt(h.line, s); const ahead = pointAt(h.line, Math.min(L, s + 70));
  const alt = lerp(38, 22, e); const z = Math.max(height(p[0], p[1]), height(ahead[0], ahead[1])) + alt;
  camPos.copy(V3(p[0] - p[2] * 25, p[1] - p[3] * 25, z)); camLook.copy(V3(lerp(ahead[0], h.pin[0], e), lerp(ahead[1], h.pin[1], e), height(h.pin[0], h.pin[1])));
  if (u >= 1) endFly();
}
function endFly() { fly = null; $('flyCard').classList.remove('show'); document.body.classList.remove('flying'); S.mode = 'aim'; aimCam(camTarget); updateHUD(); }

/* overhead map for aiming */
function openMap() {
  if (S.mode !== 'aim') return;
  S.mode = 'map'; const h = cur.hole; const pts = [S.ball, h.pin]; const bb = bboxOf(pts, 40);
  const cx = (bb.x0 + bb.x1) / 2, cy = (bb.y0 + bb.y1) / 2; const span = Math.max(bb.x1 - bb.x0, bb.y1 - bb.y0);
  const dir = [h.pin[0] - S.ball[0], h.pin[1] - S.ball[1]]; const dl = Math.hypot(dir[0], dir[1]) || 1;
  const alt = span / (2 * Math.tan(camera.fov * Math.PI / 360)) / Math.min(1, camera.aspect * 1.6) * 0.62 + 40;
  const gz = height(cx, cy);
  camTarget.pos.copy(V3(cx - dir[0] / dl * 0.5, cy - dir[1] / dl * 0.5, gz + alt)); camTarget.look.copy(V3(cx, cy, gz));
  camera.up.set(dir[0] / dl, 0, -dir[1] / dl);
  $('mapBtn').classList.add('on'); document.body.classList.add('mapping'); toast('Tap anywhere to aim there', 1800);
}
function closeMap() { document.body.classList.remove('mapping'); camera.up.set(0, 1, 0); S.mode = 'aim'; $('mapBtn').classList.remove('on'); }
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
function mapTap(ev) {
  ndc.set(ev.clientX / window.innerWidth * 2 - 1, -(ev.clientY / window.innerHeight) * 2 + 1); ray.setFromCamera(ndc, camera);
  const hit = ray.intersectObject(cur.terrain)[0]; if (!hit) return;
  const pt = [hit.point.x, -hit.point.z]; setAimTo(pt);
  if (S.club !== PUTTER) { const d = dist2(pt, S.ball); let pick = CLUBS.length - 2; for (let i = CLUBS.length - 2; i >= 0; i--) { pick = i; if (CLUBS[i].carry / M2Y * lieFactor(i) >= d - Math.min(12, d * 0.06)) break; } S.club = pick; }
  updateAim(); closeMap(); updateHUD();
}

/* ---------------- HUD ---------------- */
function totalVsPar() { let s = 0, p = 0, n = 0; S.scores.forEach((v, i) => { if (v != null) { s += v; p += holes[i].par; n++; } }); return { d: s - p, n }; }
function updateHUD() {
  if (!cur) return; const h = cur.hole;
  $('holeInfo').innerHTML = `<b>${h.n}</b><div><span>Par ${h.par} · ${yds(h.len)} yds</span><small>Shot ${S.strokes + 1}${(() => { const t = totalVsPar(); return t.n ? ` · Round ${t.d > 0 ? '+' + t.d : t.d === 0 ? 'E' : t.d} thru ${t.n}` : ''; })()}</small></div>`;
  const d = distToPin(); const onGreen = S.lie === 'green' || S.club === PUTTER;
  $('dist').innerHTML = onGreen ? `<b>${feet(d)} ft</b><span>to the cup · ${SURF[S.lie]?.name || ''}</span>` : `<b>${yds(d)} yds</b><span>plays ${yds(playsLike())} · ${SURF[S.lie]?.name || ''}</span>`;
  const c = CLUBS[S.club];
  if (c.putter) $('clubName').innerHTML = `Putter<small>Max ${S.puttRange} ft · tap to change</small>`;
  else { const full = Math.round(c.carry * lieFactor(S.club)); const need = S.aimDist ? Math.round(clamp(dist2(S.club === PUTTER ? h.pin : (S.aimLand || h.pin), S.ball) / (c.carry / M2Y * lieFactor(S.club)), 0, 1) * 100) : 100; $('clubName').innerHTML = `${c.n}<small>Full carry ${full} yds${S.lie !== 'tee' && lieFactor(S.club) < 1 ? ' (lie)' : ''}</small>`; }
  // wind relative to aim
  const rel = Math.atan2(S.wind[0], S.wind[1]) - S.yaw; $('windArrow').style.transform = `rotate(${rel}rad)`; $('windTxt').textContent = `${S.windMph} mph`;
  if (S.mode === 'aim') $('swingBtn').textContent = c.putter ? 'Putt' : 'Swing';
}
function cardHTML() {
  const rows = [[0, 9], [9, 18]].map(([a, b]) => {
    const hs = holes.slice(a, b); const par = hs.reduce((s, h) => s + h.par, 0); const sc = S.scores.slice(a, b); const tot = sc.every(v => v != null) ? sc.reduce((s, v) => s + v, 0) : '';
    const cell = (v, i) => { if (v == null) return '<td></td>'; const d = v - holes[a + i].par; return `<td class="${d < 0 ? 'u' : d > 0 ? 'o' : ''}">${v}</td>`; };
    return `<tr><th>Hole</th>${hs.map(h => `<th>${h.n}</th>`).join('')}<th>${a ? 'In' : 'Out'}</th></tr><tr><td>Yds</td>${hs.map(h => `<td>${yds(h.len)}</td>`).join('')}<td>${hs.reduce((s, h) => s + yds(h.len), 0)}</td></tr><tr><td>Par</td>${hs.map(h => `<td>${h.par}</td>`).join('')}<td>${par}</td></tr><tr><td>You</td>${sc.map(cell).join('')}<td>${tot}</td></tr>`;
  });
  const t = totalVsPar();
  return `<table>${rows[0]}</table><table>${rows[1]}</table><p class="tot">${t.n ? `Total ${t.d > 0 ? '+' + t.d : t.d === 0 ? 'Even' : t.d} through ${t.n}` : 'No holes played yet'}</p>`;
}
function showHoleDone() {
  const next = (S.hi + 1) % 18; $('doneBody').innerHTML = cardHTML();
  $('doneNext').textContent = `Next: Hole ${next + 1}`; $('done').classList.add('show');
}
function openCard() { $('cardBody').innerHTML = cardHTML(); $('card').classList.add('show'); }
function buildMenu() {
  $('menuClose').style.display = S.mode === 'menu' ? 'none' : '';
  $('holeGrid').innerHTML = holes.map((h, i) => `<button data-h="${i}"><b>${h.n}</b><span>Par ${h.par}</span><small>${yds(h.len)}</small>${S.scores[i] != null ? `<i>${S.scores[i]}</i>` : ''}</button>`).join('');
}

/* ---------------- input ---------------- */
let drag = null;
canvas.addEventListener('pointerdown', ev => {
  if (S.mode === 'fly') { endFly(); return; }
  if (S.mode === 'meter') { meterTap(); return; }
  if (S.mode === 'play') { skipPlay(); return; }
  if (S.mode === 'map') { drag = { x: ev.clientX, y: ev.clientY, map: true }; return; }
  if (S.mode === 'aim') drag = { x: ev.clientX, y: ev.clientY, yaw: S.yaw, moved: false };
});
canvas.addEventListener('pointermove', ev => {
  if (!drag || drag.map) return; const dx = ev.clientX - drag.x; if (Math.abs(dx) > 4) drag.moved = true;
  if (drag.moved) { const fine = S.club === PUTTER ? 0.0016 : 0.0034; S.yaw = drag.yaw + dx * fine; updateHUD(); updateAim(); }
});
window.addEventListener('pointerup', ev => { if (drag && drag.map && Math.hypot(ev.clientX - drag.x, ev.clientY - drag.y) < 10) mapTap(ev); drag = null; });
document.addEventListener('keydown', ev => { if (ev.code === 'Space') { ev.preventDefault(); if (S.mode === 'aim') startSwing(); else if (S.mode === 'meter') meterTap(); } });
$('swingBtn').addEventListener('pointerdown', ev => { ev.stopPropagation(); if (S.mode === 'aim') startSwing(); else if (S.mode === 'meter') meterTap(); else if (S.mode === 'play') skipPlay(); });
$('clubPrev').onclick = () => { if (S.mode !== 'aim') return; S.club = (S.club + CLUBS.length - 1) % CLUBS.length; if (S.club === PUTTER) pickPuttRange(); showSlopes(S.club === PUTTER || S.lie === 'green'); updateAim(); updateHUD(); };
$('clubNext').onclick = () => { if (S.mode !== 'aim') return; S.club = (S.club + 1) % CLUBS.length; if (S.club === PUTTER) pickPuttRange(); showSlopes(S.club === PUTTER || S.lie === 'green'); updateAim(); updateHUD(); };
$('clubName').onclick = () => { if (S.mode !== 'aim' || S.club !== PUTTER) return; const i = PUTT_RANGES.indexOf(S.puttRange); S.puttRange = PUTT_RANGES[(i + 1) % PUTT_RANGES.length]; updateAim(); updateHUD(); };
$('mapBtn').onclick = () => { if (S.mode === 'map') closeMap(); else openMap(); };
$('flyBtn').onclick = () => { if (S.mode === 'aim') flyover(); };
$('mullBtn').onclick = mulligan;
$('cardBtn').onclick = openCard;
$('aimPin').onclick = () => { if (S.mode !== 'aim') return; S.club = autoClub(); if (S.club === PUTTER) pickPuttRange(); setAimTo(aimPointFor(S.club)); updateAim(); updateHUD(); };
$('menuBtn').onclick = () => { buildMenu(); $('menu').classList.add('show'); };
$('cardClose').onclick = () => $('card').classList.remove('show');
$('doneNext').onclick = () => { $('done').classList.remove('show'); startHole((S.hi + 1) % 18); };
$('doneReplay').onclick = () => { $('done').classList.remove('show'); startHole(S.hi, { noFly: true }); };
$('holeGrid').onclick = ev => { const b = ev.target.closest('button'); if (!b) return; startHole(+b.dataset.h); };
$('play18').onclick = () => { S.scores = Array(18).fill(null); save(); startHole(0); };
$('menuClose').onclick = () => { if (S.mode === 'menu') startHole(S.hi); else $('menu').classList.remove('show'); };

function skipPlay() { if (S.play) S.play.t = S.play.res.time + 10; }

/* ---------------- main loop ---------------- */
let last = performance.now();
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  if (cur) {
    if (S.mode === 'fly' && fly) flyTick(dt);
    if (S.mode === 'meter') meterTick(dt);
    if (S.mode === 'play' && S.play) {
      const P = S.play; P.t += dt * (P.putt ? 1 : P.t > P.landT ? 1.8 : 1.15); const pts = P.res.pts; let i = 0;
      while (i < pts.length - 1 && pts[i + 1][3] <= P.t) i++;
      const a = pts[i], b = pts[Math.min(i + 1, pts.length - 1)]; const u = b[3] > a[3] ? clamp((P.t - a[3]) / (b[3] - a[3]), 0, 1) : 0;
      const x = lerp(a[0], b[0], u), y = lerp(a[1], b[1], u), z = lerp(a[2], b[2], u); placeBall([x, y, z + 0.06]);
      const arr = traceGeo.attributes.position.array; const n = Math.min(i + 1, 1999); const stride = Math.max(1, Math.ceil((i + 1) / 1999));
      let m = 0; for (let k = 0; k <= i && m < 1999; k += stride) { const v = V3(pts[k][0], pts[k][1], pts[k][2] + 0.06); arr[m * 3] = v.x; arr[m * 3 + 1] = v.y; arr[m * 3 + 2] = v.z; m++; }
      traceGeo.setDrawRange(0, P.putt ? 0 : m); traceGeo.attributes.position.needsUpdate = true;
      if (P.t >= pts[pts.length - 1][3] + 0.9) { S.play = null; finishShot(P); }
    }
    cur.cloth.rotation.y = Math.atan2(S.wind[1], S.wind[0]) + Math.sin(now / 300) * 0.15;
    const dcam = camera.position.distanceTo(ball.position); const bs = clamp(dcam / 14, 1, 9); ball.scale.set(bs, bs, bs); ballShadow.scale.set(bs, bs, bs);
    const sc = clamp(camera.position.distanceTo(cur.flag.position) / 45, 1, 14); cur.flag.scale.set(sc, sc, sc);
    updateCamera(dt); positionLabels();
  }
  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}
function positionLabels() {
  const el = $('pinLabel'); if (!cur || S.mode === 'fly' || S.mode === 'map') { el.style.display = 'none'; return; }
  const v = cur.flag.position.clone(); v.y += 2.4 * cur.flag.scale.y; v.project(camera);
  if (v.z > 1 || Math.abs(v.x) > 1.1 || Math.abs(v.y) > 1.1) { el.style.display = 'none'; return; }
  el.style.display = 'block'; el.style.left = ((v.x + 1) / 2 * window.innerWidth) + 'px'; el.style.top = ((1 - v.y) / 2 * window.innerHeight) + 'px';
  const d = distToPin(); el.textContent = (S.lie === 'green' || S.club === PUTTER) ? `${feet(d)} ft` : `${yds(d)} y`;
}
buildMenu(); $('menu').classList.add('show');
// idle scenery behind the menu: hole 1 tee view
buildHole(0); S.ball = [holes[0].line[0][0], holes[0].line[0][1]]; S.yaw = Math.atan2(holes[0].line[1][0] - S.ball[0], holes[0].line[1][1] - S.ball[1]); S.club = 0; S.mode = 'menu'; aimCam(camTarget); placeBall(S.ball); aimRing.visible = false; arcLine.visible = false;
requestAnimationFrame(frame);
window.__game = { camera, ball, camTarget, S, holes, simulate, surfaceAt, height, CLUBS, startHole, fire, shotParams, speedFor, flatCarry, buildHole, prepShot, finishShot };
