"""How large must the openings in the soles be?  The parts of the skeleton that stick out (the foot tabs) are cut with the plate
at every moment of the folding; the union of all cuts is what has to be open."""
import json, sys, os, numpy as np
from shapely.geometry import Polygon, MultiPoint
from shapely.ops import unary_union
import design, fold, order, bone, body, art, unfold as U
M = U.M; H = os.path.dirname(os.path.abspath(__file__))
def cuts(D, seq, plate, pieces, sub=24):
    """plate: name; pieces: list of convex (x, z) polygons of the skeleton. Returns the cuts in the plate's own frame (art.local)"""
    R, t, T1 = order.to_body(D); c = U.name2[order.BONE_ON]; Rc, tc = T1[c]; i = U.name2[plate]; f = D['faces'][i]
    P3 = [np.array([(x, y, z) for x, z in list(p.exterior.coords)[:-1] for y in (bone.Y0 - bone.T / 2, bone.Y0 + bone.T / 2)]) for p in pieces]
    P3 = [((X - t) @ R - tc) @ Rc for X in P3]                      # in the frame of the plate that holds the skeleton
    Tm = np.array(f['T']); A = Tm[:, :2]; face = Polygon(f['sheet']); frac = {j: 0. for j in D['order']}; out = []
    for st in seq:
        g = [U.name2[n] for n in st['faces']]
        for q in np.linspace(0, 1, sub + 1):
            for j in g: frac[j] = q
            P = fold.pose(D['flat'], D['parent'], D['order'], D['ang'], frac); Ri, ti = P[i]; Rb, tb = P[c]
            for X in P3:
                W = (X @ Rb.T + tb - ti) @ Ri                       # in the sheet frame of the moving plate: z = 0 is the plate
                s, pts = W[:, 2], []
                for a in range(len(W)):
                    for b in range(a + 1, len(W)):
                        if s[a] * s[b] <= 0 and s[a] != s[b]: pts.append(W[a, :2] + (W[b, :2] - W[a, :2]) * s[a] / (s[a] - s[b]))
                if len(pts) < 3: continue
                h = MultiPoint(pts).convex_hull
                if h.geom_type == 'Polygon' and h.intersects(face): out.append((st['faces'][0], q, h))
    inv = lambda p: (np.asarray(p) - Tm[:, 2]) @ A                  # A is a rotation
    return [(n, q, Polygon(inv(h.exterior.coords))) for n, q, h in out]
if __name__ == '__main__':
    D = design.make(os.path.join(H, 'net.json')); seq = json.load(open(os.path.join(H, sys.argv[1] if len(sys.argv) > 1 else 'order.json')))
    c = cuts(D, seq, 'sole_R', [Polygon([(9, -2.6), (15, -2.6), (15, 3), (9, 3)])]); u = unary_union([h for n, q, h in c]).bounds; x0, x1, y0, y1 = design.SOLE_OPEN
    room = min(u[0] - x0, x1 - u[2], u[1] - y0, y1 - u[3]); print('foot tab passes', [round(v, 2) for v in u], 'opening', design.SOLE_OPEN, 'while folding', sorted({n for n, q, h in c}))
    print('OK  ' if room > .25 else 'BAD ', f'smallest gap {room:.2f} mm. The ears need no such check: they are pushed in from outside at the end')
