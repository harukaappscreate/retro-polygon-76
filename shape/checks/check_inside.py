"""Do the skeleton, its parts and the display fit into the closed figure?  Reads only data/figure.json.
Every inner thing is sampled as points; each point must lie inside the body and keep its distance to every plate."""
import json, os, sys, numpy as np
from shapely.geometry import Polygon, Point
H = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(os.path.join(H, '..', 'data', 'figure.json')))
F = [(f['name'], np.array(f['body'])) for f in J['mesh']['faces']]
T = np.array([[P[0], P[k], P[k + 1]] for n, P in F for k in range(1, len(P) - 1)]); own = [n for n, P in F for k in range(1, len(P) - 1)]
def inside(p):
    """solid angle: 4 pi inside, 0 outside (works for any closed body)"""
    a, b, c = T[:, 0] - p, T[:, 1] - p, T[:, 2] - p; la, lb, lc = (np.linalg.norm(v, axis=1) for v in (a, b, c))
    n = np.einsum('ij,ij->i', a, np.cross(b, c)); d = la * lb * lc + np.einsum('ij,ij->i', a, b) * lc + np.einsum('ij,ij->i', b, c) * la + np.einsum('ij,ij->i', c, a) * lb
    return abs(2 * np.arctan2(n, d).sum()) > 6.28
NEAR = {}
def near(p):
    best = (1e9, '')
    for n, P in F:
        k = sum(np.cross(P[i] - P[0], P[(i + 1) % len(P)] - P[0]) for i in range(len(P))); k /= np.linalg.norm(k); h = (p - P[0]) @ k; e = P[1] - P[0]; e = e / np.linalg.norm(e); g = np.cross(k, e)
        q = Polygon([((v - P[0]) @ e, (v - P[0]) @ g) for v in P]).distance(Point((p - P[0]) @ e, (p - P[0]) @ g)); best = min(best, (float(np.hypot(h, q)), n))
    return best
def grid(b, s=2.0):
    ax = [np.linspace(a, c, max(2, int((c - a) / s) + 1)) for a, c in zip(b[::2], b[1::2])]
    return [np.array((x, y, z)) for i, x in enumerate(ax[0]) for j, y in enumerate(ax[1]) for k, z in enumerate(ax[2]) if i in (0, len(ax[0]) - 1) or j in (0, len(ax[1]) - 1) or k in (0, len(ax[2]) - 1)]
B = J['bone']; y0 = B['plane_y']; t = B['thickness'] / 2; things = {}
O = Polygon(B['outline'])
for p in B['parts']: things[p['name']] = grid((p['x'] - p['w'] / 2, p['x'] + p['w'] / 2, y0 - t - p['height'], y0 - t, p['z'] - p['h'] / 2, p['z'] + p['h'] / 2))
s = B['speaker']; things['SPEAKER'] = [np.array((s['x'] + s['d'] / 2 * np.cos(a), y, s['z'] + s['d'] / 2 * np.sin(a))) for a in np.linspace(0, 6.283, 49) for y in (y0 + t, y0 + t + s['height'])]
d = B['display']; things['DISPLAY'] = grid([d[k] for k in ('x0', 'x1', 'y0', 'y1', 'z0', 'z1')])
c = np.array(O.exterior.coords); things['SKELETON'] = [np.array((x, y, z)) for x, z in c for y in (y0 - t, y0 + t) if z > 1.0]      # the feet go through their openings
R0 = Polygon(J['ear']['tab']); ye = J['ear']['plane_y']; te = J['ear']['thickness'] / 2; A, B_ = np.array([28., 129.]), np.array([16., 142.]); nn = np.array([.735, .678])
things['EAR TAB'] = [np.array((x, y, z)) for x, z in np.array(R0.exterior.segmentize(1.0).coords) for y in (ye - te, ye + te) if (np.array((x, z)) - A) @ nn < -1.0]      # what is 1 mm and more behind the skin
bad = 0
for n, pts in things.items():
    out = [p for p in pts if not inside(p)]; m = min((near(p) for p in pts)); ok = not out and m[0] > .5; bad += not ok
    print('OK  ' if ok else 'BAD ', f'{n:9s} {len(pts):4d} points, outside {len(out)}, nearest plate {m[0]:.2f} mm ({m[1]})')
for p in B['parts']:
    q = Polygon([(p['x'] + a * p['w'] / 2, p['z'] + b * p['h'] / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); ok = O.contains(q); bad += not ok
    if not ok: print('BAD  part not on the board', p['name'])
# the two cables. Upright connector, from its drawing: the housing is 3.9 mm high, a cable goes 2.45 mm into it, so the end of the cable stands 1.35 mm above the board
R = 1.0; w = J['mesh']['window'] / 2; zc = (F[[f[0] for f in F].index('face_front')][1][:, 2]); zc = (zc.min() + zc.max()) / 2; yf = -25 + .08; end = y0 - t - 1.35; con = {p['name']: p for p in B['parts']}
# the tongue: from the upper edge of the window, once round behind the plate, over the display, into the connector
up = d['z1'] + .3 - (zc + w); L = np.pi * R + up + np.pi / 2 * R + np.hypot(end - (yf + 3 * R), con['SKIN']['z'] - (d['z1'] + .3 + R)); has = J['mesh']['tongue']['length']; ok = L <= has - .5; bad += not ok
print('OK  ' if ok else 'BAD ', f"tongue: needs {L:.1f} mm, has {has} mm")
# the cable of the display: 19.70 +- 0.50 mm, leaves the lower edge 0.4 mm behind the front, turns back in its bending area (3 mm long), then goes up a little to the connector. Contacts look up at both connectors
R = 1.5; ya = d['y0'] + .4; L = np.pi / 2 * R + np.hypot(end - (ya + R), con['LCD']['z'] - (d['z0'] - R)); ok = L <= 19.2 - .5; bad += not ok
print('OK  ' if ok else 'BAD ', f"cable of the display: needs {L:.1f} mm, has 19.2 to 20.2 mm; bend {np.pi/2*R:.1f} mm long, room for it 3.0")
print('ALL OK' if not bad else f'{bad} BAD'); sys.exit(bad > 0)
