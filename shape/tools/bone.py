"""The bone board (FR-4, 1.6 mm) in the plane y = Y0, and the floor board. x, z in mm, z = 0 is the top of the floor."""
import numpy as np, math
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
import body
T = 1.6
Y0 = -1.0        # nearly the middle; further forward, the legs can not be folded round it any more
M = body.build()
def section(y=0., names=None):
    """cut of the closed body with the plane y: list of segments -> polygon"""
    from shapely.ops import polygonize, linemerge
    from shapely.geometry import LineString
    seg = []
    for f in M.f:
        P = M.v[f]; pts = []
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            if (a[1] - y) * (b[1] - y) < 0:
                t = (y - a[1]) / (b[1] - a[1]); q = a + (b - a) * t; pts.append((round(q[0], 5), round(q[2], 5)))
        if len(pts) == 2 and pts[0] != pts[1]: seg.append(LineString(pts))
    return unary_union(list(polygonize(unary_union(seg))))
def room(clear=1.0):
    """what is free for a 1.6 mm board at y=0 with some air"""
    p = None
    for y in (Y0 - T / 2 - .3, Y0, Y0 + T / 2 + .3):
        s = section(y); p = s if p is None else p.intersection(s)
    return p.buffer(-clear, join_style=2)
EAR = [(21.1, 135.6), (26.7, 133.2), (36.1, 147.6), (34.3, 156.2), (23.7, 144.0)]
EAR_Y = Y0 - T          # the ear is a small board of its own; its tab lies on the front of the skeleton
SKIN = ((28., 129.), (16., 142.))      # where crown_side cuts any plane y = const
def ear():
    """right ear: (whole piece, part outside the skin, tab). Pushed in from outside through the slit, stands on its shoulders, soldered to the golden crown"""
    A, B = np.array(SKIN[0]), np.array(SKIN[1]); e = (B - A) / np.linalg.norm(B - A); n = np.array([e[1], -e[0]]); n = n if n[0] > 0 else -n
    m = lambda s0, s1, h0, h1: Polygon([A + e * s0 + n * h0, A + e * s1 + n * h0, A + e * s1 + n * h1, A + e * s0 + n * h1])
    far = m(-40, 40, .1, 60); b0, b1 = np.array(EAR[0]), np.array(EAR[1]); ax = np.array([.3939, .9191]); w = np.array([ax[1], -ax[0]])
    c = (b0 + b1) / 2; c = c - ax * ((c - A) @ n) / (ax @ n); s = (c - A) @ e          # where the axis meets the skin
    out = unary_union([Polygon(EAR).intersection(far), m(s - 4.6, s + 4.6, .1, 1.7)]).buffer(.5).buffer(-1.0).buffer(.5).intersection(far)
    tab = Polygon([c + w * 2.8 + ax * 1.0, c - w * 2.8 + ax * 1.0, c - w * 2.8 - ax * 9.4, c - w * 1.6 - ax * 11, c + w * 1.6 - ax * 11, c + w * 2.8 - ax * 9.4])
    return unary_union([out, tab]).buffer(.01).buffer(-.01), out, tab
def bone():
    r = room(1.0)
    head = box(-24.5, 88.5, 24.5, 134.0)
    parts = [head, box(-9.5, 70, 9.5, 90), box(-14.5, 41, 14.5, 74),
             box(-54.5, 61.0, 54.5, 68.0)]
    for s in (1, -1):
        parts.append(Polygon([(s * 7, 0), (s * 7, 45), (s * 14.5, 45), (s * 15.5, 30), (s * 17, 0)]))
    b = unary_union(parts).intersection(r)
    for s in (1, -1):     # feet go through the soles into the floor
        b = unary_union([b, box(*sorted((s * 9.0, s * 15.0))[:1], -T - 1.0, sorted((s * 9.0, s * 15.0))[1], 3)])
    b = b.buffer(.6).buffer(-1.2).buffer(.6)
    return b
if __name__ == '__main__':
    b = bone(); print(b.geom_type, [round(x, 1) for x in b.bounds], 'cm2', b.area / 100, 'room', room().geom_type)
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, a = plt.subplots(figsize=(7, 8))
    s = section(Y0)
    for p in getattr(s, 'geoms', [s]): a.plot(*p.exterior.xy, 'k', lw=1)
    r = room()
    for p in getattr(r, 'geoms', [r]): a.plot(*p.exterior.xy, 'c', lw=.6)
    a.fill(*b.exterior.xy, color='#d9a441', alpha=.6); a.set_aspect('equal'); a.grid(alpha=.3); plt.savefig('../bone.png', dpi=80)
