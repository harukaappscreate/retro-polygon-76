"""Search for a one-piece, mirror-symmetric net of the figure, with room for a solder tab at every seam."""
import sys, json, math, random, time
import numpy as np
from shapely.geometry import Polygon, box
from shapely.strtree import STRtree
from shapely import affinity
import body

M = body.build()
NF = len(M.f)
E = body.edges(M)
name2 = {n: i for i, n in enumerate(M.name)}
def mirror_of(i):
    n = M.name[i]
    if n.endswith('_R'): return name2[n[:-2] + '_L']
    if n.endswith('_L'): return name2[n[:-2] + '_R']
    return i
MIR = [mirror_of(i) for i in range(NF)]
KIND = ['C' if MIR[i] == i else ('R' if M.name[i].endswith('_R') else 'L') for i in range(NF)]

# flat shape of each face, seen from outside, any frame
def flat(P):
    n = body.normal(P); n /= np.linalg.norm(n)
    x = P[1] - P[0]; x /= np.linalg.norm(x); y = np.cross(n, x)
    return np.c_[(P - P[0]) @ x, (P - P[0]) @ y]
F2 = [flat(M.v[f]) for f in M.f]

# dual edges between faces of the half figure (C and R)
D = []   # (fa, fb, (va, vb), type)
for (a, b), v in E.items():
    fa, fb = v[0][0], v[1][0]
    ka, kb = KIND[fa], KIND[fb]
    if 'L' in (ka, kb): continue
    D.append((fa, fb, (a, b), 'CC' if ka == kb == 'C' else 'x', M.part[fa] != M.part[fb] and not (M.part[fa][:4] == M.part[fb][:4] == 'body')))
HALF = [i for i in range(NF) if KIND[i] != 'L']
CEN = [i for i in HALF if KIND[i] == 'C']

def dihedral(fa, fb, a, b):
    na = body.normal(M.v[M.f[fa]]); nb = body.normal(M.v[M.f[fb]])
    na /= np.linalg.norm(na); nb /= np.linalg.norm(nb)
    f = M.f[fa]; i = f.index(a)
    if f[(i + 1) % len(f)] != b: a, b = b, a
    d = M.v[b] - M.v[a]; d /= np.linalg.norm(d)
    return math.atan2(np.dot(np.cross(na, nb), d), np.dot(na, nb))   # + = mountain (convex)

def place(tree, root):
    """tree: set of indices into D. returns pos: face -> 2D points; parent info"""
    adj = {i: [] for i in HALF}
    for k in tree:
        fa, fb, e = D[k][:3]; adj[fa].append((fb, e, k)); adj[fb].append((fa, e, k))
    P = {}
    # root upright: world up of the face = +y on the sheet, mirror axis on x=0
    f = M.f[root]; q = F2[root]
    # map: use the central edge direction (x axis)
    V = M.v[f]
    n = body.normal(V); n /= np.linalg.norm(n)
    up = np.array([0, 0, 1.0]); up = up - n * (up @ n)
    if np.linalg.norm(up) < .2: up = np.array([0, -1.0, 0]); up = up - n * (up @ n)
    up /= np.linalg.norm(up); ex = np.cross(up, n)
    P[root] = np.c_[V @ ex, V @ up]
    order = [root]; par = {root: None}
    for i in order:
        for j, (a, b), k in adj[i]:
            if j in P: continue
            fi, fj = M.f[i], M.f[j]
            A, B = P[i][fi.index(a)], P[i][fi.index(b)]
            a2, b2 = F2[j][fj.index(a)], F2[j][fj.index(b)]
            u = B - A; w = b2 - a2
            c = (u @ w) / (w @ w); s = (w[0] * u[1] - w[1] * u[0]) / (w @ w)
            R = np.array([[c, -s], [s, c]])
            P[j] = (F2[j] - a2) @ R.T + A
            par[j] = (i, (a, b), k); order.append(j)
    return P, par, order

def valid(tree):
    """central faces hang together by central edges only, and every R face once"""
    if len(tree) != len(HALF) - 1: return False
    p = {i: i for i in HALF}
    def find(x):
        while p[x] != x: p[x] = p[p[x]]; x = p[x]
        return x
    for k in tree:
        a, b = find(D[k][0]), find(D[k][1])
        if a == b: return False
        p[a] = b
    # central part connected on its own
    p2 = {i: i for i in CEN}
    def f2(x):
        while p2[x] != x: x = p2[x]
        return x
    n = 0
    for k in tree:
        if D[k][3] == 'CC':
            a, b = f2(D[k][0]), f2(D[k][1])
            if a != b: p2[a] = b; n += 1
    return n == len(CEN) - 1

TD = 5.0   # tab depth
def tab(A, B, d=TD, t=1.0):
    """tab outside edge A->B (face on the left of A->B, tab on the right)"""
    L = np.linalg.norm(B - A); u = (B - A) / L; n = np.array([u[1], -u[0]])
    s = min(d * t, L * .36); 
    return np.array([A + u * .35, A + u * (s + .2) + n * d, B - u * (s + .2) + n * d, B - u * .35])

def cost(tree, root, full=False, tabs=True, W=214., H=480., cap=1e9):
    P, par, order = place(tree, root)
    sgn = None
    c = 0.
    polys = []
    for i in HALF: polys.append(Polygon(P[i]))
    # side of the right half
    for i in CEN:
        for v, q in zip(M.f[i], P[i]):
            if M.v[v][0] > 1: sgn = np.sign(q[0]); break
        if sgn: break
    mp = {i: affinity.scale(p, -1, 1, origin=(0, 0)) for i, p in zip(HALF, polys) if KIND[i] == 'R'}
    allp = polys + list(mp.values()); ids = HALF + [MIR[i] for i in mp]
    T = STRtree(allp)
    ov = 0
    small = [p.buffer(-.12) for p in polys]
    nb = 0
    for i, p in enumerate(small):
        for j in T.query(p):
            if ids[j] == HALF[i] : continue
            if j < len(HALF) and j < i: continue
            a = p.intersection(allp[j]).area
            if a > .05: ov += a; nb += 1
    xy = np.vstack([P[i] for i in HALF])
    w = 2 * np.abs(xy[:, 0]).max(); h = np.ptp(xy[:, 1])
    c = ov + 25 * nb
    c += 40 * max(0, w - W + 12) + 40 * max(0, h - H) + .012 * w * h / 10
    x = sum(1 for k in tree if D[k][4])
    c += 28 * max(0, x - 4)
    info = dict(ov=ov, nb=nb, w=w, h=h, cross=x)
    if not tabs: return (c, info, P, par, order) if full else c
    if c > cap and not full: return c + 60
    # tabs
    seams = []
    for k, (fa, fb, (a, b), ty, _) in enumerate(D):
        if k in tree: continue
        seams.append((fa, fb, a, b))
    big = STRtree(allp); fp = []
    miss = 0; chosen = []
    placed = []; under = {}
    todo = []
    for fa, fb, a, b in seams:
        opt = []
        for f, g in ((fa, fb), (fb, fa)):
            F = M.f[f]; i = F.index(a); A, B = (a, b) if F[(i + 1) % len(F)] == b else (b, a)
            pa, pb = P[f][F.index(A)], P[f][F.index(B)]
            ln = np.linalg.norm(pb - pa); got = False
            for d, u0, u1 in ((5.0, 0, 1), (4.2, 0, 1), (3.5, 0, 1), (3.1, 0, 1), (5.0, 0, .62), (5.0, .38, 1), (5.0, .22, .78), (4.2, 0, .5), (4.2, .5, 1)) + (((5.0, 0, .84), (5.0, .16, 1), (5.0, .1, .9)) if full else ()):
                if u1 - u0 < 1 and (ln * (u1 - u0) < 15): continue
                qa, qb = pa + (pb - pa) * u0, pa + (pb - pa) * u1
                t = Polygon(tab(qa, qb, d)); tb = t.buffer(.25)
                bad = 0
                for j in big.query(tb):
                    if ids[j] == f: continue
                    bad += tb.intersection(allp[j]).area
                if KIND[f] == 'R' and (np.array(t.exterior.coords)[:, 0] * sgn).min() < .15: bad += 5
                if bad > 1e-6: continue
                # the tab as it lies under its neighbour g
                G = M.f[g]; ga, gb = P[g][G.index(A)], P[g][G.index(B)]; ga, gb = ga + (gb - ga) * u0, ga + (gb - ga) * u1
                q = Polygon(tab(gb, ga, d))
                if not q.within(polys[HALF.index(g)].buffer(.25)):
                    q = Polygon(tab(ga, gb, d))
                    if not q.within(polys[HALF.index(g)].buffer(.25)): continue
                if KIND[g] == 'C' and KIND[f] == 'R' and q.intersects(affinity.scale(q, -1, 1, origin=(0, 0))): continue
                opt.append((d - (0 if u1 - u0 == 1 else 1.3 * (2 - u1 + u0)) - (3 if M.name[g] == 'face_front' else 0), f, g, A, B, t, q, (d, u0, u1)))
                if u1 - u0 == 1 and not full: break
        todo.append((len({o[1] for o in opt}) if full else len(opt), opt, (fa, fb, a, b)))
    todo.sort(key=lambda z: z[0])
    for n, opt, s in todo:
        ok = None
        for o in sorted(opt, key=lambda z: -z[0]):
            tb = o[5].buffer(.2)
            if all(not tb.intersects(q) for q in placed) and all(not o[6].intersects(q) for q in under.get(o[2], [])): ok = o; break
        if ok is None: miss += 1; chosen.append((s, None))
        else: placed.append(ok[5]); under.setdefault(ok[2], []).append(ok[6]); chosen.append((s, (ok[7][0],) + ok[1:6] + (ok[7][1:],)))
    c += 170 * miss
    info['miss'] = miss; info['seams'] = len(seams)
    return (c, info, P, par, order, chosen, sgn) if full else c

def random_tree(rng):
    ed = list(range(len(D)))
    # central chain: drop one random central edge
    cc = [k for k in ed if D[k][3] == 'CC']; x = [k for k in ed if D[k][3] != 'CC']
    rng.shuffle(cc); rng.shuffle(x)
    p = {i: i for i in HALF}
    def find(q):
        while p[q] != q: q = p[q]
        return q
    t = set()
    for k in cc + x:
        a, b = find(D[k][0]), find(D[k][1])
        if a != b: p[a] = b; t.add(k)
    return t

def move(tree, rng):
    while True:
        k = rng.randrange(len(D))
        if k in tree: continue
        # cycle through k
        adj = {}
        for q in tree:
            a, b = D[q][0], D[q][1]; adj.setdefault(a, []).append((b, q)); adj.setdefault(b, []).append((a, q))
        s, g = D[k][0], D[k][1]
        prev = {s: None}; st = [s]
        while st:
            z = st.pop()
            if z == g: break
            for y, q in adj.get(z, []):
                if y not in prev: prev[y] = (z, q); st.append(y)
        path = []; z = g
        while prev[z]: path.append(prev[z][1]); z = prev[z][0]
        r = rng.choice(path)
        t = set(tree); t.remove(r); t.add(k)
        if valid(t): return t

def anneal(seed, secs, root, start=None, Tm=120):
    rng = random.Random(seed)
    t = start or random_tree(rng); c = cost(t, root); best = (c, set(t)); T0 = time.time(); n = 0
    while True:
        f = (time.time() - T0) / secs
        if f > 1: break
        T = Tm * (1 - f) ** 2 + 1
        t2 = move(t, rng)
        if rng.random() < .25: t2 = move(t2, rng)
        c2 = cost(t2, root, cap=c + 4 * T); n += 1
        if c2 < c or rng.random() < math.exp((c - c2) / T):
            t, c = t2, c2
            if c < best[0]: best = (c, set(t))
    return best, n

if __name__ == '__main__':
    from multiprocessing import Pool
    secs = float(sys.argv[1]); s0 = int(sys.argv[2]); n = int(sys.argv[3])
    root = name2['back']
    starts = [None] * n; Tm = 120
    if len(sys.argv) > 4:
        old = [r for f in sys.argv[4:] for r in json.load(open(f))]; old.sort(key=lambda r: r['cost']); Tm = 45
        starts = [set(old[i % min(len(old), max(4, n // 2))]['tree']) for i in range(n)]
    with Pool(4) as p:
        res = p.starmap(anneal, [(s0 + i, secs, root, starts[i], Tm) for i in range(n)])
    res.sort(key=lambda r: r[0][0])
    out = []
    for (c, t), k in res:
        inf = cost(t, root, full=True)[1]
        print(round(c, 1), k, {a: round(float(b), 1) for a, b in inf.items()}); out.append(dict(cost=c, tree=sorted(t), info={a: float(b) for a, b in inf.items()}))
    json.dump(out, open(f'../nets_{s0}.json', 'w'))
