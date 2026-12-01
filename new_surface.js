function surfaceAt(x, y) {
  for (const g of greens) if (inBB(g.bb, x, y) && pip(x, y, g.poly)) return 'green';
  for (const b of bunkers) if (inBB(b.bb, x, y) && pip(x, y, b.poly)) return 'bunker';
  for (const t of teeBoxes) if (inBB(t.bb, x, y)) { const [a, b] = teeLocal(t, x, y); if (a < 0 && b < 0) return 'tee'; }
  for (const w of ponds) if (inBB(w.bb, x, y) && pip(x, y, w.poly)) return 'water';
  for (const g of greens) if (inBB(g.bbF, x, y) && edgeDist(x, y, g.poly) < 2.2) return 'fringe';
  for (const f of fairways) if (inBB(f.bb, x, y) && pip(x, y, f.poly)) return 'fairway';
  for (const w of water) if (inBB(w.bb, x, y) && pip(x, y, w.poly)) return 'hazard';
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
  water: { e: 0, f: 1, mu: 9, lie: 1, name: 'Water' },
  ob: { e: .20, f: .50, mu: .5, lie: 1, name: 'Out of bounds' },
};
