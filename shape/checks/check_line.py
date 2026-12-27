"""Electrical test of the line that feels the seams: a small network, every seam opened in turn, and 2,000 random mixes."""
import os, sys, random, numpy as np, json
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'tools'))
import design, wires
from shapely.geometry import LineString, Point
TT = os.path.join(H, '..', 'tools'); D = design.make(os.path.join(TT, 'net.json')); R = wires.build(D, {(a, c): v for a, c, v in json.load(open(os.path.join(TT, 'shift.json')))})
P = [LineString(p) for p in R['pieces']]; at = lambda q: int(np.argmin([p.distance(Point(q)) for p in P]))
bars = {}      # soldered seam: its tab joins the piece of copper that ends at the first rivet and the one that starts at the last
for s in R['seams']:
    x = D['seams'][s['k']]['on_g']; a, b = at(x[0]), at(x[-1]); assert a != b and P[a].distance(Point(x[0])) < .02 and P[b].distance(Point(x[-1])) < .02; bars[s['k']] = (a, b)
tap = [at(t) for t in R['taps']]
def read(closed):
    p = list(range(len(P)))
    def f(x):
        while p[x] != x: x = p[x]
        return x
    for k in closed: a, b = bars[k]; p[f(a)] = f(b)
    return [f(tap[i]) == f(tap[i + 1]) for i in range(15)]
allk = set(bars); L = [set(int(s['k']) for s in l) for l in R['links']]; ok = True
ok &= read(allk) == [True] * 15; print('all closed ->', sum(read(allk)), 'of 15 links')
ok &= read(set()) == [False] * 15; print('all open ->', sum(read(set())), 'of 15 links')
bad = [k for k in allk if read(allk - {k}) != [k not in l for l in L]]; ok &= not bad; print('one seam open: the right link goes, and no other:', len(allk) - len(bad), 'of', len(allk))
rng = random.Random(1); n = 0
for _ in range(2000): c = {k for k in allk if rng.random() < .85}; n += read(c) == [l <= c for l in L]
ok &= n == 2000; print('random mixes read right:', n, 'of 2000'); print('OK' if ok else 'BAD'); sys.exit(0 if ok else 1)
