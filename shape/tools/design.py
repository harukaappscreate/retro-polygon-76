"""From the chosen net to one file with everything: faces, folds, seams, tabs, rivets, the outline, the sensing loop."""
import json, math, sys
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity
import unfold as U, fold, body, art
M = U.M
T_FLEX = .147      # mm, two copper layers with white film (PCBWay stack-up for FPC)
R_BEND = 1.5       # mm, 10 x the thickness
RIV_IN = 2.15       # rivet to edge
HOLE, PAD, TABPAD = 1.0, 1.8, 2.4

def load(path='net.json'):
    return json.load(open(path))

def make(netfile):
    r = load(netfile); root = U.name2[r['root']]
    flat, parent, order, ang, chosen, sgn = fold.full_tree(set(r['tree']), root)
    vmir = {}
    for v, p in enumerate(M.v):
        vmir[v] = M.idx[tuple(round(float(x), 4) + 0.0 for x in p * [-1, 1, 1])]
    seams = []
    for (fa, fb, a, b), o in chosen:
        if o is None: raise SystemExit(f'no tab for {M.name[fa]} {M.name[fb]}')
        d, f, g, A, B, t, (u0, u1) = o
        q = np.array(t.exterior.coords)[:-1]
        seams.append(dict(f=f, g=g, A=A, B=B, d=d, tab=q, u=(u0, u1)))
        cen = U.KIND[f] == 'C' and U.KIND[g] == 'C'
        if not cen:
            f2, g2 = U.MIR[f], U.MIR[g]
            seams.append(dict(f=f2, g=g2, A=vmir[B], B=vmir[A], d=d, tab=(q * [-1, 1])[::-1], u=(1 - u1, 1 - u0)))
    # sheet <-> local frame of the picture
    faces = []
    for i in range(len(M.f)):
        L = art.local(i); S = flat[i]
        a, b = L[1] - L[0], S[1] - S[0]
        c = (a @ b) / (a @ a); s = (a[0] * b[1] - a[1] * b[0]) / (a @ a)
        T = np.array([[c, -s, 0], [s, c, 0]]); T[:, 2] = S[0] - T[:, :2] @ L[0]
        assert np.abs(L @ T[:, :2].T + T[:, 2] - S).max() < 1e-6, M.name[i]
        faces.append(dict(name=M.name[i], part=M.part[i], v=M.f[i], sheet=S, local=L, T=T, parent=parent[i], angle=math.degrees(ang.get(i, 0))))
    # rivets
    for s in seams:
        f, g = s['f'], s['g']; A3, B3 = M.v[s['A']], M.v[s['B']]; L0 = np.linalg.norm(B3 - A3); s['len'] = L0; d = s['d']; L = L0 * (s['u'][1] - s['u'][0]); off = L0 * ((s['u'][0] + s['u'][1]) / 2 - .5)
        s['angle'] = math.degrees(U.dihedral(f, g, s['A'], s['B']))
        tp = min(d, L * .36) + .2; dep = RIV_IN + PAD / 2
        xm = L / 2 - .35 - dep / d * tp - PAD / 2 - .1
        n = 1 if xm < 1.35 else (3 if xm > 11 else 2)
        xs = [0.] if n == 1 else ([-xm * .85, xm * .85] if n == 2 else [-xm * .9, 0., xm * .9])
        xs = [x + off for x in xs]; s['riv'] = xs
        def pts(face, sign):
            F = M.f[face]; S = flat[face]; a, b = S[F.index(s['A'])], S[F.index(s['B'])]
            u = (b - a) / L0; m = (a + b) / 2; n = np.array([-u[1], u[0]])   # left of A->B
            c = S.mean(0); inward = n if (c - m) @ n > 0 else -n
            return [m + u * x + inward * sign * RIV_IN for x in xs]
        s['on_g'] = pts(g, 1); s['on_tab'] = pts(f, -1)
        # gold spot on the tab: as large as the tab and its neighbours allow, keeping 0.35 mm of film at the edge
        tq = Polygon(s['tab']); F_ = M.f[f]; h0, h1 = flat[f][F_.index(s['A'])], flat[f][F_.index(s['B'])]; free = [LineString([tq.exterior.coords[k], tq.exterior.coords[k + 1]]) for k in range(len(tq.exterior.coords) - 1)]
        free = [e for e in free if e.interpolate(.5, normalized=True).distance(LineString([h0, h1])) > .5]
        rad = min([1.2] + [min(e.distance(Point(p)) for e in free) - .35 for p in s['on_tab']] + [np.linalg.norm(s['on_tab'][k] - s['on_tab'][k + 1]) / 2 - .12 for k in range(len(xs) - 1)]); s['rad'] = rad
        P = M.v[M.f[g]]; ng = body.normal(P); ng /= np.linalg.norm(ng)
        u = (B3 - A3) / L0; inw = np.cross(ng, u); m = (A3 + B3) / 2
        if (P.mean(0) - m) @ inw < 0: inw = -inw
        s['p3'] = [m + u * x + inw * RIV_IN for x in xs]; s['n3'] = ng
    return dict(net=r, root=root, faces=faces, order=order, seams=seams, flat=flat, parent=parent, ang=ang)

SOLE_OPEN = (-5.9, .9, -12.25, -3.3)      # sole_R in its own frame: openings.py says where the foot tab passes while the last folds close
def slits():
    """openings that let the ears (crown_side) and the foot tabs of the skeleton (sole) through. name -> polygon in the face's own frame"""
    import bone
    out = {}; T_ = bone.T / 2 + .3
    for i, n in enumerate(M.name):
        if n.startswith('sole'):
            x0, x1, y0, y1 = SOLE_OPEN; out[n] = box(x0, y0, x1, y1) if n.endswith('R') else box(-x1, y0, -x0, y1)
        if n.startswith('crown_side'):
            o, r, u, nn = art.frame(i); s = 1 if n.endswith('R') else -1; A, B = (np.array([s * p[0], bone.EAR_Y, p[1]]) for p in bone.SKIN); d = (B - A) / np.linalg.norm(B - A)
            l = LineString([(p[0], p[2]) for p in (A, B)]); x = l.buffer(.02).intersection(affinity.scale(bone.ear()[2], s, 1, origin=(0, 0))); ts = [l.project(Point(q)) for q in x.exterior.coords]
            P, Q = A + d * (min(ts) - .35), A + d * (max(ts) + .35); y = np.array([0, 1., 0]); yy = y - nn * (y @ nn); yy /= np.linalg.norm(yy); w = T_ / abs(yy @ y)
            loc = lambda p: np.array([(p - o) @ r, (p - o) @ u]); out[n] = Polygon([loc(P - yy * w), loc(Q - yy * w), loc(Q + yy * w), loc(P + yy * w)])
    return out
TONGUE = (14.5, 27.5)       # the connector takes 14.50 +- 0.07; width, length: cut out of the window, hangs on its upper edge. 1.5 mm are cut away in front of its end
def window():
    """what is really cut away: the window without the tongue"""
    w = art.WIN / 2; tw = TONGUE[0] / 2
    g = box(-w, -w, w, w).difference(box(-tw, w - TONGUE[1], tw, w + 1))
    g = g.buffer(-.7, join_style=1).buffer(.7, join_style=1)      # round corners, also at the root of the tongue
    return g
def to_sheet(D, i, g):
    T = D['faces'][i]['T']; return affinity.affine_transform(g, [T[0, 0], T[0, 1], T[1, 0], T[1, 1], T[0, 2], T[1, 2]])
def outline(D):
    P = [Polygon(f['sheet']).buffer(.02, join_style=2) for f in D['faces']] + [Polygon(s['tab']).union(LineString([D['flat'][s['f']][M.f[s['f']].index(s['A'])], D['flat'][s['f']][M.f[s['f']].index(s['B'])]]).buffer(.05)) for s in D['seams']]
    P += [Polygon(s['tab']).buffer(.36, join_style=2).intersection(Polygon(D['flat'][s['f']]).buffer(1)) for s in D['seams']]
    u = unary_union(P).buffer(-.02, join_style=2)
    u = u.buffer(-.3).buffer(.3).buffer(.3).buffer(-.3)     # round inner corners, no hair-thin pieces
    return u

if __name__ == '__main__':
    D = make(sys.argv[1]); o = outline(D)
    for n, p in slits().items(): b = p.bounds; print(n, 'opening', [round(v, 2) for v in b], 'room to the edge', round(Polygon(art.local(U.name2[n])).exterior.distance(p), 2))
    print(o.geom_type, 'area cm2', o.area / 100, 'bounds', [round(x, 1) for x in o.bounds])
    print('seams', len(D['seams']), 'rivets', sum(len(s['riv']) for s in D['seams']), 'single', sum(len(s['riv']) == 1 for s in D['seams']))
