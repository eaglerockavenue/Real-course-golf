/* ---------------- courses ---------------- */
const COURSES = {
  rc: { name: 'Rustic Canyon', place: 'Moorpark, CA', by: 'Gil Hanse, Geoff Shackelford & Jim Wagner (2002)', hazard: 'Barranca', aerial: [-729, 758.633, -1310.186, 1322] },
  an: { name: 'Angeles National', place: 'Sunland, CA', by: 'Nicklaus Design (2004)', hazard: 'Penalty area', aerial: [-864, 871.2, -664.6, 665] },
  ike: { name: 'The Ike', place: 'Industry Hills · City of Industry, CA', by: 'William F. Bell (1979)', hazard: 'Penalty area', aerial: [-914, 898, -604.8, 732] },
};
let D, E, greens, bunkers, water, ponds, fairways, roughs, course, holes, teeBoxes, TREES = [], AER = null;
function buildFeatures(key) {
  D = parseGeo(document.getElementById('geo_' + key).textContent);
  E = parseElev(document.getElementById('elev_' + key).textContent);
  greens = D.greens.map(poly => {
    const c = centroid(poly); let fit = E.fits[0], bd = 1e9; for (const f of E.fits) { const d = Math.hypot(f[0] - c[0], f[1] - c[1]); if (d < bd) { bd = d; fit = f; } }
    const rad = Math.max(...poly.map(p => dist2(p, c)));
    // greens are built flatter than the hillside under them: keep the tilt direction, cap the grade near 2.5%
    const gr = Math.hypot(fit[3], fit[4]); const k = gr > 0.025 ? 0.025 / gr : 1; fit = [fit[0], fit[1], fit[2], fit[3] * k, fit[4] * k, fit[5] * 0.35, fit[6] * 0.35, fit[7] * 0.35];
    return { poly, c, fit, rad, bb: bboxOf(poly), bbF: bboxOf(poly, 3), bbW: bboxOf(poly, 10), h0: baseH(fit[0], fit[1]) };
  });
  bunkers = D.bunkers.map(poly => ({ poly, bb: bboxOf(poly) }));
  water = D.water.map(poly => ({ poly, bb: bboxOf(poly) }));
  ponds = D.ponds.map(poly => ({ poly, bb: bboxOf(poly) }));
  fairways = D.fairways.map(poly => ({ poly, bb: bboxOf(poly) }));
  roughs = D.rough.map(poly => ({ poly, bb: bboxOf(poly) }));
  course = D.course;
  holes = D.holes.map(h => {
    const L = lineLen(h.line); const end = h.line[h.line.length - 1];
    let green = greens[0], bd = 1e9; for (const g of greens) { const d = dist2(g.c, end); if (d < bd) { bd = d; green = g; } }
    let pin = D.pins[0]; bd = 1e9; for (const p of D.pins) { const d = dist2(p, end); if (d < bd) { bd = d; pin = p; } }
    if (!pip(pin[0], pin[1], green.poly)) pin = green.c.slice();
    const hw = h.par === 3 ? 13 : 23;
    const s0 = h.par === 3 ? Math.max(0, L - 50) : Math.min(150, L * 0.4), s1 = L - green.rad * 0.5;
    const corr = subLine(h.line, s0, s1);
    return { ...h, len: L, green, pin, hw, corr, cbb: bboxOf(corr, hw + 1), rbb: bboxOf(corr, hw + 11) };
  });
  greens.forEach(g => g.hole = holes.find(h => h.green === g));
  teeBoxes = D.tees.map(c => {
    let best = holes[0], bd = 1e9; for (const h of holes) { const d = dist2(h.line[0], c); if (d < bd) { bd = d; best = h; } }
    const a = best.line[0], b = best.line[1]; const L = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const t = { c, dx: (b[0] - a[0]) / L, dy: (b[1] - a[1]) / L, hl: 6.5, hw: 4.5 }; t.bb = bboxOf([c], 8); t.bbW = bboxOf([c], 13); t.h0 = baseH(c[0], c[1]); return t;
  });
  SURF.hazard.name = COURSES[key].hazard;
}
