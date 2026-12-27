"""Checks the figure on paper: the body is closed, the sheet folds into it, nothing overlaps, everything keeps its distance.
Reads only data/figure.json and data/mesh.dxf, not the programs that made them."""
import json, math, os, sys, numpy as np, ezdxf
from shapely.geometry import Polygon, LineString, Point
from shapely.strtree import STRtree
H = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(H, '..', 'data'); J = json.load(open(os.path.join(DATA, 'figure.json'))); F = J['mesh']['faces']; ok = True
def say(t, good, v=''):
    global ok; ok &= bool(good); print('OK  ' if good else 'BAD ', t, v)
# 1 closed body: every edge belongs to exactly two faces, in opposite directions
key = lambda p: tuple(np.round(p, 2)); E = {}
for f in F:
    P = [key(p) for p in f['body']]
    for a, b in zip(P, P[1:] + P[:1]): E.setdefault(frozenset((a, b)), []).append((a, b))
say('every edge joins two faces', all(len(v) == 2 and v[0] == v[1][::-1] for v in E.values()), f'{len(F)} faces, {len(E)} edges')
flat = 0
for f in F: P = np.array(f['body']); q = P - P.mean(0); flat = max(flat, np.linalg.svd(q)[1][-1] if len(P) > 3 else 0)
say('all faces are flat', flat < .01, f'{flat:.4f} mm')
# 2 sheet and body have the same shapes
d = 0
for f in F:
    a, b = np.array(f['sheet']), np.array(f['body']); d = max(d, max(abs(np.linalg.norm(a[i] - a[j]) - np.linalg.norm(b[i] - b[j])) for i in range(len(a)) for j in range(i)))
say('a face has the same size flat and standing', d < .01, f'{d:.4f} mm')
# 3 fold the sheet: rotate every plate around its fold, compare with the body
ix = {f['name']: i for i, f in enumerate(F)}
def rot(_, ax, a):
    c, s = math.cos(a), math.sin(a); x, y, z = ax; C = 1 - c
    return np.array([[c+x*x*C, x*y*C-z*s, x*z*C+y*s], [y*x*C+z*s, c+y*y*C, y*z*C-x*s], [z*x*C-y*s, z*y*C+x*s, c+z*z*C]])
T = {}; todo = [f['name'] for f in F]
while todo:
    for n in list(todo):
        f = F[ix[n]]
        if f['parent'] is None: T[n] = (np.eye(3), np.zeros(3)); todo.remove(n); continue
        if f['parent'] not in T: continue
        A, B = np.array(F[ix[f['parent']]]['sheet']), np.array(f['sheet']); com = [p for p in A if np.min(np.linalg.norm(B - p, axis=1)) < .005]
        i = [int(np.argmin(np.linalg.norm(A - c, axis=1))) for c in com]
        a, b = (com[0], com[1]) if (i[0] + 1) % len(A) == i[1] else (com[1], com[0])
        ax = np.r_[b - a, 0]; ax /= np.linalg.norm(ax); R = rot(None, ax, math.radians(f['angle'])); p = np.r_[a, 0]; Rp, tp = T[f['parent']]; T[n] = (Rp @ R, Rp @ (p - R @ p) + tp); todo.remove(n)
A = np.vstack([np.c_[f['sheet'], np.zeros(len(f['sheet']))] @ T[f['name']][0].T + T[f['name']][1] for f in F]); B = np.vstack([f['body'] for f in F])
ca, cb = A.mean(0), B.mean(0); u, _, vt = np.linalg.svd((A - ca).T @ (B - cb)); s = np.sign(np.linalg.det(u @ vt)); R = (u @ np.diag([1, 1, s]) @ vt).T; g = np.abs((A - ca) @ R.T + cb - B).max()
say('folded, all 76 plates land in their place', g < .1 and s > 0, f'largest gap {g:.3f} mm')
# 4 nothing overlaps on the sheet
P = [Polygon(f['sheet']) for f in F]; t = STRtree(P); ov = max([P[i].buffer(-.02).intersection(P[j]).area for i in range(len(P)) for j in t.query(P[i]) if i != j] or [0]); say('no two faces overlap on the sheet', ov < .01, f'{ov:.4f} mm2')
# 5 the DXF
D = ezdxf.readfile(os.path.join(DATA, 'mesh.dxf')).modelspace(); L = {}
for e in D: L.setdefault(e.dxf.layer, []).append(e)
rings = [Polygon([p[:2] for p in e.get_points()]) for e in L['EDGE']]; rings.sort(key=lambda p: -p.area); outer, holes = rings[0], rings[1:]
say('one outline, openings inside it', all(outer.contains(h) for h in holes) and len(holes) == 5, f'{len(holes)} openings: window, 2 ears, 2 feet'); sheet = outer
tip = max((Polygon([p[:2] for p in e.get_points()]) for e in L['TONGUE_STIFFENER']), key=lambda p: p.area); win = max(holes, key=lambda h: h.area)      # cut its root through: then the tongue must fall out as a piece of its own
for h in holes: sheet = sheet.difference(h)
root = min((win.bounds[1], win.bounds[3]), key=lambda y: -abs(y - tip.centroid.y)); out = [g for g in sheet.difference(LineString([(tip.bounds[0] - 2, root), (tip.bounds[2] + 2, root)]).buffer(.05)).geoms if g.intersects(tip.centroid)]; say('the tongue is cut free on three sides', out[0].area < 14.6 * 28, f'{out[0].bounds[2] - out[0].bounds[0]:.1f} x {out[0].bounds[3] - out[0].bounds[1]:.1f} mm, {min(abs(tip.bounds[1] - win.bounds[1]), abs(tip.bounds[3] - win.bounds[3])):.2f} mm free in front of its end')
say('the sheet is one piece', sheet.geom_type == 'Polygon', f'{sheet.bounds[2]:.1f} x {sheet.bounds[3]:.1f} mm'); say('fits the factories (220 x 698 and 234 x 490 mm)', sheet.bounds[2] < 218 and sheet.bounds[3] < 488)
pads = [(Point(e.dxf.center.x, e.dxf.center.y), e.dxf.radius) for e in L['RIVET_PTH'] if e.dxf.radius > .6]; tabs = [(Point(e.dxf.center.x, e.dxf.center.y), e.dxf.radius) for e in L['TAB_PAD_F_MASK']]; snd = [(Point(e.dxf.center.x, e.dxf.center.y), e.dxf.radius) for e in L['SOUND_NPTH']]
edge = min(sheet.exterior.distance(p) - r for p, r in pads + tabs); say('copper of the rivets to the edge >= 0.3', edge >= .3, f'{edge:.2f}')
al = pads + tabs + snd; mn = min(al[i][0].distance(al[j][0]) - al[i][1] - al[j][1] for i in range(len(al)) for j in range(i)); say('rivets and pads apart >= 0.2', mn >= .2, f'{mn:.2f}')
ln = [LineString([p[:2] for p in e.get_points()]) for e in L['WIRES_B_CU']]; lp = [LineString([p[:2] for p in e.get_points()]) for e in L['LOOP_B_CU']]
ww = min(ln[i].distance(ln[j]) for i in range(len(ln)) for j in range(i)); say('wires apart: centre to centre >= 0.2 (0.10 wide, 0.10 apart)', ww >= .199, f'{ww:.2f}'); say('number of wires', len(ln) == 26, len(ln))
wr = min(l.distance(p) - r - .05 for l in ln for p, r in pads); say('wires to rivets >= 0.1', wr >= .069, f'{wr:.2f}')
wl = []
for l in ln:
    for q in lp:
        d = l.distance(q)
        if d < 1e-6: wl.append(0)
        else: wl.append(d)
say('26 wires, 16 of them touch the line, once each', sum(v == 0 for v in wl) == 16); say('all others keep 0.1 from it', min(v for v in wl if v > 0) >= .1, f'{min(v for v in wl if v > 0):.2f}')
we = min(sheet.boundary.distance(l) for l in [LineString(l.coords[:-2]) for l in ln if len(l.coords) > 3]); say('wires to any edge >= 0.3', we >= .299, f'{we:.2f}')
gold = [Polygon([p[:2] for p in e.get_points()]) for e in L['GOLD_F_MASK']]; ink = [Polygon([p[:2] for p in e.get_points()]) for e in L['INK_F_SILK']]
gp = min(g.exterior.distance(p) - r if not g.contains(p) else -1 for g in gold for p, r in pads); say('gold areas keep off the rivets >= 0.2', gp >= .2, f'{gp:.2f}')
fold = [LineString([(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)]) for e in L['FOLD']]; pf = min(l.distance(p) - .5 for l in fold for p, r in pads); print('    nearest rivet hole to a fold line', round(pf, 2), 'mm')
Z = [Polygon([p[:2] for p in e.get_points()]) for e in L['BEND_ZONE']]; zt = STRtree(Z)
go = sum(g.intersection(Z[j]).area for g in gold for j in zt.query(g)); say('gold lies outside the bends (nickel is brittle)', go < 1, f'{go:.2f} mm2 in all')
vis = {n for n in ('face_front', 'face_fc_R', 'face_fc_L', 'face_side_R', 'face_side_L')}; io = sum(k.intersection(Z[j]).area for k in ink for j in zt.query(k)); print('    print that lies in a bend (it may crack, only looks):', round(io), 'mm2')
hp = sum(p.buffer(.5).intersection(Z[j]).area for p, r in pads for j in zt.query(p.buffer(.5))); say('no plated hole in a bend', hp < .01, f'{hp:.2f} mm2')
V = {n: Point(t['via']) for n, t in J['mesh']['touch'].items()}; TC = [Polygon([p[:2] for p in e.get_points()]) for e in L['TOUCH_CU']]
own = all(any(g.contains(v.buffer(.3)) for g in TC) and sum(l.distance(v) < .01 for l in ln) == 1 for v in V.values()); vb = min(z.distance(v) for z in Z for v in V.values()); say('10 touch wires come up under their own gold, 1.5 mm and more from a bend', own and len(V) == 10 and vb >= 1.5, f'{vb:.2f}')
vw = min(sorted(l.distance(v) for l in ln)[1] - .3 - .05 for v in V.values()); vl = min(l.distance(v) - .35 for l in lp for v in V.values()); say('their pads keep 0.1 from other wires and the line', min(vw, vl) >= .1, f'{vw:.2f} / {vl:.2f}')
sh = [Point(*p) for p in J['mesh']['sound_holes']]; vs = min(l.distance(p) - .6 - .05 for l in ln + lp for p in sh); say('sound holes keep 0.3 from every wire', vs >= .3, f'{len(sh)} holes, {vs:.2f}')
sys.exit(0 if ok else 1)
