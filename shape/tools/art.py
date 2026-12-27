"""The picture on the board. Everything is made of three things a flex board has: white coverlay, gold (coverlay open), black print.
Drawn per face in its own upright frame (u right, v up, mm, seen from outside), as pixels of 1 mm like the textures of early 3D games."""
import numpy as np, math, os
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union
from shapely import affinity
import body
M = body.build()
HERE = os.path.dirname(os.path.abspath(__file__))
WIN = 29.0      # window for the display

def frame(i):
    """3D frame of a face: origin, right, up"""
    P = M.v[M.f[i]]; n = body.normal(P); n /= np.linalg.norm(n)
    up = np.array([0, 0, 1.]) ; up = up - n * (up @ n)
    if np.linalg.norm(up) < .3:
        up = np.array([0, 1., 0]) if n[2] > 0 else np.array([0, -1., 0])
        up = up - n * (up @ n)
    up /= np.linalg.norm(up); r = np.cross(up, n)
    a = Polygon(np.c_[P @ r, P @ up]); c = a.centroid
    ou = 0. if abs(r[0]) > .99 and '_' not in M.name[i][-2:] else c.x
    lo = (P @ up).min(); hi = (P @ up).max()
    o = r * ou + up * (lo + hi) / 2 + n * (P[0] @ n)
    return o, r, up, n

def local(i):
    o, r, u, n = frame(i); P = M.v[M.f[i]] - o
    return np.c_[P @ r, P @ u]

# ---- font ----------------------------------------------------------------
def load_font():
    g = {}; cur = None; rows = None
    for l in open(os.path.join(HERE, 'haruka_apps_6x6.bdf')):
        w = l.split()
        if not w: continue
        if w[0] == 'ENCODING': cur = int(w[1])
        elif w[0] == 'BBX': bb = tuple(map(int, w[1:]))
        elif w[0] == 'BITMAP': rows = []
        elif w[0] == 'ENDCHAR': g[chr(cur)] = (bb, rows); rows = None
        elif rows is not None: rows.append(int(w[0], 16) << (0 if len(w[0]) == 2 else 0))
    return g
FONT = load_font()
def text(s, x, y, px, align=0):
    """pixels of a line of text; x,y = left (or centre) of the top line"""
    out = []; adv = 6
    X = x - (len(s) * adv - 1) * px / 2 if align == 0 else x
    for ch in s:
        (w, h, ox, oy), rows = FONT[ch]
        for r, bits in enumerate(rows):
            for c in range(8):
                if bits >> (7 - c) & 1:
                    yy = y - (6 - 1 - oy - h + 1 + r) * px
                    out.append(box(X + (c + ox) * px, yy - px, X + (c + ox + 1) * px, yy))
        X += adv * px
    return out

def sprite(rows, x, y, px=1.0, ch='#'):
    """centre x, y"""
    h, w = len(rows), max(map(len, rows)); out = []
    for r, l in enumerate(rows):
        c = 0
        while c < len(l):
            if l[c] in ch:
                e = c
                while e < len(l) and l[e] in ch: e += 1
                out.append(box(x + (c - w / 2) * px, y + (h / 2 - r - 1) * px, x + (e - w / 2) * px, y + (h / 2 - r) * px)); c = e
            else: c += 1
    return out

def dither(x0, y0, x1, y1, px=1.0, k=2):
    out = []
    nx, ny = round((x1 - x0) / px), round((y1 - y0) / px)
    for j in range(ny):
        for i in range(nx):
            if (i + j) % k == 0: out.append(box(x0 + i * px, y0 + j * px, x0 + (i + 1) * px, y0 + (j + 1) * px))
    return out

HEART = [" ##   ## ", "#### ####", "#########", "#########", " ####### ", "  #####  ", "   ###   ", "    #    "]

def art(i):
    """returns dict: ink, gold, hole (shapely, local frame), margin already kept from the folds"""
    n = M.name[i]; side = n[-2:] if n[-2:] in ('_R', '_L') else ''; b = n[:-2] if side else n
    L = local(i); F = Polygon(L); x0, y0, x1, y1 = F.bounds
    flip = -1 if side == '_L' else 1        # drawings on the left are mirrored, words are not
    ink, gold, hole, words = [], [], [], []
    keep = F.buffer(-1.15, join_style=2)     # nothing across a fold
    if b == 'face_front':
        w = WIN / 2; hole = [box(-w, -w, w, w)]
        ink = [F.buffer(-.0)]
    elif b == 'face_fc':
        ink = [F]
    elif b == 'face_side':
        # end of the visor, ear cup
        fx = min(L, key=lambda p: M.v[M.f[i]][list(map(tuple, L)).index(tuple(p))][1])[0]
        s = 1 if fx > 0 else -1      # s: direction of the front in this frame
        xf = max(abs(x0), abs(x1)) * s
        ink = [box(min(xf, xf - s * 4), y0 + 6, max(xf, xf - s * 4), y1 - 4), box(min(xf - s * 4, xf - s * 5), y0 + 8, max(xf - s * 4, xf - s * 5), y1 - 6)]
        c = Point(-s * 2.5, 0)
        o = lambda r: Polygon([(c.x + r * math.cos(a), c.y + r * math.sin(a)) for a in np.radians(np.arange(22.5, 360, 45))])
        ink.append(o(9.5).difference(o(7.2))); gold = [o(6.0)]
    elif b == 'face_back':
        words = text('RETRO', 0, 14.5, 1.0) + text('POLYGON', 0, 6.5, .8) 
        ink = [box(-15.5, 15.6, 15.5, 16.6), box(-15.5, .2, 15.5, 1.2)]
        words += text('76 POLYGONS', 0, -2.2, .45) + text('79 SEAMS', 0, -6.0, .45) + text('1 SHEET', 0, -9.8, .45)
        words += text('HARUKA_APPS 2026', 0, -14.0, .3)
    elif b in ('crown_front', 'crown_side', 'crown_back', 'crown_fc', 'crown_bc', 'top'):
        gold = [F.buffer(-1.5, join_style=2)]
    elif b in ('jaw_front', 'jaw_side'):
        for k in (-6, -3, 0, 3, 6): ink.append(box(k - .5, -1.5, k + .5, 1.5))
    elif b in ('chin', 'occiput', 'underjaw'):
        ink = dither(-24, -8, 24, 8, 1.0)
    elif b in ('collar', 'nape', 'shoulder'):
        ink = [box(-30, y0, 30, y0 + 0)]
        ink = dither(-24, 0, 24, 6, 1.0)
    elif b == 'chest':
        for s in (-1, 1): ink.append(box(s * 11 - 2, y0, s * 11 + 2, y1))
        ink.append(box(-9, -1, 9, 1))
        ink += [box(-3, -3, 3, 3)]; gold = sprite(["####", "#  #", "#  #", "####"], 0, 0)
    elif b == 'belly':
        for s in (-1, 1): ink.append(box(s * 11 - 2, 1, s * 11 + 2, y1))
        gold = sprite(HEART, 0, 3.0, 1.4)
        ink.append(box(-30, y0 + 1.5, 30, y0 + 5.5)); gold += [box(-4, y0 + 1, 4, y0 + 6)]
        ink = [unary_union(ink).difference(box(-5, y0, 5, y0 + 6.6))]
        gold = [unary_union(gold).difference(box(-2, y0 + 2.6, 2, y0 + 4.4))]
    elif b == 'flank':
        ink = [box(-30, y0 + 1.5, 30, y0 + 5.5)]
    elif b == 'back':
        ink = [box(-30, y0 + 1.5, 30, y0 + 5.5), box(-13, -3.5, 13, y1)]
        for r in range(4):
            for c in range(7):
                hole.append(Point((c - 3) * 3.0 + (1.5 if r % 2 else 0) - .75, -1.4 + r * 2.8).buffer(.6))
    elif b == 'upback':
        ink = [box(-13, y0, 13, 3.0), box(-12, 3.0, 12, 4.0)]
        ink = [unary_union(ink).difference(unary_union([box(-9, -3.5, 9, -.5)]))] + text('1UP', 0, 0, .1)[:0]
        gold = [box(-8, -2.8, 8, -1.2)]
    elif b.startswith('sleeve'):
        s = 1 if side == '_R' else -1
        if b == 'sleeve_back': s = -s
        if b in ('sleeve_top', 'sleeve_under'): s = s
        # the hand is where x grows
        V = M.v[M.f[i]]; hx = L[np.argmax(np.abs(V[:, 0]))][0]; s = np.sign(hx)
        e = max(abs(x0), abs(x1))
        for a, w in ((3, 2), (6.5, 1)): ink.append(box(min(s * (e - a), s * (e - a - w)), -20, max(s * (e - a), s * (e - a - w)), 20))
    elif b.startswith('glove') or b == 'tip':
        gold = [F.buffer(-1.55, join_style=2)]
        if b in ('glove_front', 'glove_back'):
            V = M.v[M.f[i]]; s = np.sign(L[np.argmax(np.abs(V[:, 0]))][0]); e = max(abs(x0), abs(x1))
            cut = [box(min(s * (e - 8), s * e), k - .3, max(s * (e - 8), s * e), k + .3) for k in (-2.6, 0, 2.6)]
            gold = [gold[0].difference(unary_union(cut))]
    elif b == 'shin_front':
        ink = [box(-4, -2, 4, 5), box(-3, 5, 3, 6), box(-3, -3, 3, -2)]
        ink = [unary_union(ink).difference(unary_union(dither(-3, -1, 3, 4)))]
    elif b in ('shin_out', 'shin_back', 'shin_in'):
        ink = [box(-20, y0 + 1.2, 20, y0 + 2.2)]
    elif b.startswith('boot'):
        gold = [F.intersection(box(-40, y0 + 5.2, 40, y1)).buffer(-1.2, join_style=2)]
        ink = [box(-40, y0, 40, y0 + 4.2)]
    elif b == 'sole':
        for k in range(-16, 17, 4): ink.append(box(-20, k, 20, k + 2))
        ink = [unary_union(ink).difference(box(-7, -4.5, 7, 4.5))]
    if b in ('crown_side', 'sole'):
        import design
        if not hasattr(art, 'slits'): art.slits = design.slits()
        hole = [art.slits[n]]
    g = unary_union(gold) if gold else Polygon(); k = unary_union(ink + words) if ink or words else Polygon()
    h = unary_union(hole) if hole else Polygon()
    inside = keep if b not in ('face_front', 'face_fc') else F.buffer(-.0)
    g = g.intersection(keep); k = k.intersection(F if b in ('face_front', 'face_fc') else F.buffer(-.75, join_style=2))
    if not h.is_empty: g = g.difference(h.buffer(.6 if b == 'crown_side' else .5)); k = k.difference(h.buffer(.25))
    k = k.difference(g.buffer(.2)) if not g.is_empty else k
    return dict(ink=k, gold=g, hole=h)

def polys(g):
    if g.is_empty: return []
    return [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if p.geom_type == 'Polygon' and p.area > 1e-4]

if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.path import Path; from matplotlib.patches import PathPatch
    names = [k for k in range(len(M.f)) if not M.name[k].endswith('_L')]
    fig, ax = plt.subplots(5, 9, figsize=(20, 13))
    for a in ax.flat: a.set_axis_off(); a.set_aspect('equal')
    def pp(a, p, c, z):
        vs, cs = [], []
        for r in [p.exterior] + list(p.interiors):
            q = np.array(r.coords); vs += q.tolist(); cs += [Path.MOVETO] + [Path.LINETO] * (len(q) - 2) + [Path.CLOSEPOLY]
        a.add_patch(PathPatch(Path(vs, cs), fc=c, ec='none', zorder=z))
    for a, i in zip(ax.flat, names):
        r = art(i); F = Polygon(local(i)); pp(a, F, '#f2f0ea', 1)
        for p in polys(r['ink']): pp(a, p, '#16161a', 2)
        for p in polys(r['gold']): pp(a, p, '#d9a441', 3)
        for p in polys(r['hole']): pp(a, p, '#5080c0', 4)
        a.set_title(M.name[i], fontsize=8); a.autoscale()
    for a in ax.flat: a.set_facecolor('#888')
    fig.patch.set_facecolor('#999'); plt.tight_layout(); plt.savefig('../art.png', dpi=60)
