# merge traced fairways, drop far water, report card vs line lengths: python3 geo_finish.py key x0 x1 y0 y1
import sys, json, math
sys.path.insert(0, '/home/claude/rc/tools'); from geoinfo import pts
K = sys.argv[1]; x0, x1, y0, y1 = map(float, sys.argv[2:6]); KEEPF = True
CARD = json.load(open('/home/claude/rc/tools/cards_wa.json'))[K]['yards'][0]
L = [l.rstrip('\n') for l in open(f'/home/claude/rc/geo_{K}.txt')]
out = []
for l in L:
    if l[0] == 'A':
        p = pts(l); cx = sum(q[0] for q in p) / len(p); cy = sum(q[1] for q in p) / len(p)
        if not (x0 < cx < x1 and y0 < cy < y1): continue
    if l[0] == 'F' and KEEPF is False: continue
    out.append(l)
out += json.load(open(f'/tmp/{K}_fair.json'))['F']
open(f'/home/claude/rc/geo_{K}.txt', 'w').write('\n'.join(out) + '\n')
for l in out:
    if l[0] == 'H':
        n = int(l.split()[0][1:].split('/')[0]); p = pts(l); Lm = sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1)) * 1.0936
        print(n, round(Lm), CARD[n - 1], round(CARD[n - 1] - Lm), p[0])
