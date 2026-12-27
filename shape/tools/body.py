"""The figure as a closed low-poly mesh. mm. x = right as you look at it, y = away from you, z = up. Front is -y.
Right half and centre are written down; the left half is a mirror."""
import numpy as np

# ---- numbers to play with ------------------------------------------------
LEG = [  # z, x0, x1, y_front, y_back
    (0.0, 3.5, 25.5, -22.0, 11.0),    # sole
    (13.0, 4.5, 22.5, -11.0, 10.0),   # ankle
    (37.0, 4.0, 18.0, -9.0, 9.0)]     # hip
CHEST = (58.0, 18.0, -14.0, 10.0)     # z, half width, y front, y back : lower edge of the arm root
SHOULDER = (71.0, 18.0, -8.5, 10.0)
NECK = (79.0, 12.0, -7.0, 8.0)
ARM = [(38.0, 1.12), (57.0, 0.72)]    # x of cuff and of the tip, size against the root
HEAD = [ # z, half width, y front, y back, chamfer
    (84.5, 21.0, -17.5, 18.5, 0.0),   # jaw
    (91.0, 28.0, -25.0, 23.0, 9.0),   # cheek
    (129.0, 28.0, -25.0, 24.0, 9.0),  # brow
    (142.0, 16.0, -12.0, 13.0, 4.5)]  # crown


class Mesh:
    def __init__(s):
        s.v = []; s.idx = {}; s.f = []; s.name = []; s.part = []
    def vid(s, p):
        k = tuple(round(float(c), 4) + 0.0 for c in p)
        if k not in s.idx:
            s.idx[k] = len(s.v); s.v.append(np.array(k))
        return s.idx[k]
    def add(s, name, part, pts):
        ids = []
        for p in pts:
            i = s.vid(p)
            if not ids or ids[-1] != i: ids.append(i)
        if ids[0] == ids[-1]: ids.pop()
        s.f.append(ids); s.name.append(name); s.part.append(part)


def rect(z, x0, x1, yf, yb):
    return [(x0, yf, z), (x1, yf, z), (x1, yb, z), (x0, yb, z)]


def octo(z, a, yf, yb, c):
    """right half ring, starting at the front: mirrored by the caller"""
    return [(a - c, yf, z), (a, yf + c, z), (a, yb - c, z), (a - c, yb, z)]


def mir(pts):
    return [(-x, y, z) for x, y, z in reversed(pts)]


def build():
    m = Mesh()
    def both(name, part, pts):
        m.add(name + '_R', part + '_R', pts)
        m.add(name + '_L', part + '_L', mir(pts))
    def quad(a, b, i, j):  # a = lower ring, b = upper ring
        return [a[i], a[j], b[j], b[i]]
    # legs
    r = [rect(*k) for k in LEG]
    both('sole', 'leg', [r[0][3], r[0][2], r[0][1], r[0][0]])
    for k, n in ((0, 'boot'), (1, 'shin')):
        for side, i, j in (('front', 0, 1), ('out', 1, 2), ('back', 2, 3), ('in', 3, 0)):
            both(f'{n}_{side}', 'leg', quad(r[k], r[k + 1], i, j))
    zh, hx0, hx1, hf, hb = LEG[2]
    m.add('crotch', 'body', [(-hx0, hb, zh), (hx0, hb, zh), (hx0, hf, zh), (-hx0, hf, zh)])
    # torso
    zc, ca, cf, cb = CHEST; zs, sa, sf, sb = SHOULDER; zn, na, nf, nb = NECK
    m.add('belly', 'body', [(-hx1, hf, zh), (-hx0, hf, zh), (hx0, hf, zh), (hx1, hf, zh), (ca, cf, zc), (-ca, cf, zc)])
    m.add('back', 'body', [(hx1, hb, zh), (hx0, hb, zh), (-hx0, hb, zh), (-hx1, hb, zh), (-ca, cb, zc), (ca, cb, zc)])
    both('flank', 'body', [(hx1, hf, zh), (hx1, hb, zh), (ca, cb, zc), (ca, cf, zc)])
    m.add('chest', 'body', [(-ca, cf, zc), (ca, cf, zc), (sa, sf, zs), (-sa, sf, zs)])
    m.add('upback', 'body', [(ca, cb, zc), (-ca, cb, zc), (-sa, sb, zs), (sa, sb, zs)])
    m.add('collar', 'body', [(-sa, sf, zs), (sa, sf, zs), (na, nf, zn), (-na, nf, zn)])
    m.add('nape', 'body', [(sa, sb, zs), (-sa, sb, zs), (-na, nb, zn), (na, nb, zn)])
    both('shoulder', 'body', [(sa, sf, zs), (sa, sb, zs), (na, nb, zn), (na, nf, zn)])
    # arms: root ring, seen from the tip
    root = np.array([(ca, cf, zc), (ca, cb, zc), (sa, sb, zs), (sa, sf, zs)], float)
    cen = root.mean(0)
    rings = [root]
    for x, k in ARM:
        q = cen + (root - cen) * k; q[:, 0] = x; rings.append(q)
    rings = [[tuple(p) for p in q] for q in rings]
    for k, n in ((0, 'sleeve'), (1, 'glove')):
        for side, i, j in (('under', 0, 1), ('back', 1, 2), ('top', 2, 3), ('front', 3, 0)):
            both(f'{n}_{side}', 'arm', quad(rings[k], rings[k + 1], i, j))
    both('tip', 'arm', rings[2])
    # head
    R = [octo(*k) for k in HEAD]
    nr = [(na, nf, zn), (na, nb, zn)]
    m.add('chin', 'head', [(-na, nf, zn), (na, nf, zn), R[0][0], (-R[0][0][0],) + R[0][0][1:]])
    m.add('occiput', 'head', [(na, nb, zn), (-na, nb, zn), (-R[0][3][0],) + R[0][3][1:], R[0][3]])
    both('underjaw', 'head', [nr[0], nr[1], R[0][2], R[0][1]])
    X = lambda p: (-p[0], p[1], p[2])
    for k, n in ((0, 'jaw'), (1, 'face'), (2, 'crown')):
        a, b = R[k], R[k + 1]
        m.add(f'{n}_front', 'head', [X(a[0]), a[0], b[0], X(b[0])])
        m.add(f'{n}_back', 'head', [a[3], X(a[3]), X(b[3]), b[3]])
        both(f'{n}_fc', 'head', quad(a, b, 0, 1))
        both(f'{n}_side', 'head', quad(a, b, 1, 2))
        both(f'{n}_bc', 'head', quad(a, b, 2, 3))
    t = R[3]
    m.add('top', 'head', t + [X(p) for p in reversed(t)])
    m.v = np.array(m.v)
    return m


def normal(P):
    n = np.zeros(3)
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n += np.cross(a, b)
    return n / 2


def edges(m):
    e = {}
    for fi, f in enumerate(m.f):
        for i in range(len(f)):
            a, b = f[i], f[(i + 1) % len(f)]
            e.setdefault((min(a, b), max(a, b)), []).append((fi, a, b))
    return e


def check(m):
    out = {}
    e = edges(m)
    out['faces'] = len(m.f); out['verts'] = len(m.v); out['edges'] = len(e)
    out['open_edges'] = [k for k, v in e.items() if len(v) != 2]
    out['same_way'] = [k for k, v in e.items() if len(v) == 2 and v[0][1] == v[1][1]]
    fl = 0
    vol = 0
    for f in m.f:
        P = m.v[f]; n = normal(P); u = n / np.linalg.norm(n)
        fl = max(fl, np.abs((P - P.mean(0)) @ u).max())
        for i in range(1, len(f) - 1): vol += np.dot(P[0], np.cross(P[i], P[i + 1])) / 6
    out['flatness_mm'] = fl; out['volume_cm3'] = vol / 1000
    out['tris'] = sum(len(f) - 2 for f in m.f)
    out['area_cm2'] = sum(np.linalg.norm(normal(m.v[f])) for f in m.f) / 100
    L = [np.linalg.norm(m.v[a] - m.v[b]) for a, b in e]
    out['edge_min_max'] = (min(L), max(L))
    out['size'] = (m.v.min(0), m.v.max(0))
    return out


if __name__ == '__main__':
    m = build()
    for k, v in check(m).items(): print(k, v)
