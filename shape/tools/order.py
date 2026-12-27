"""Find a folding order: start from the closed body and take one fold (or a mirror pair) open at a time, never through another plate.
Reversed, that is the order for folding by hand."""
import json, sys, math, numpy as np
import design, unfold as U, body, fold, bone
M = U.M
SHR = .55            # mm: plates are tested a little smaller, neighbours touch at their edges
def plates(D):
    """list of (owner face, 2D polygon on the sheet, is_tab, seam index)"""
    out = []
    for i, f in enumerate(D['faces']):
        S = f['sheet']; out.append((i, S, -1))
    for k, s in enumerate(D['seams']): out.append((s['f'], s['tab'], k))
    return out
def shrink(S, d=SHR):
    from shapely.geometry import Polygon
    p = Polygon(S).buffer(-d, join_style=2)
    if p.is_empty: p = Polygon(S).buffer(-d / 2, join_style=2)
    return np.array(p.exterior.coords)[:-1]
def tris(D):
    """triangles on the sheet: (n,3,2), plate id"""
    T, own, tab = [], [], []
    for i, S, k in plates(D):
        q = shrink(S)
        for j in range(1, len(q) - 1): T.append([q[0], q[j], q[j + 1]]); own.append(i); tab.append(k)
    return np.array(T), np.array(own), np.array(tab)
def seg_tri(P, Q, T):
    """segments P->Q (n,3) against triangles T (m,3,3): n x m hits"""
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; n = np.cross(e1, e2)
    d = Q - P
    den = d @ n.T; num = np.einsum('mk,mk->m', T[:, 0], n)[None] - P @ n.T
    with np.errstate(divide='ignore', invalid='ignore'): t = num / den
    ok = (np.abs(den) > 1e-9) & (t > 0) & (t < 1)
    I, J = np.nonzero(ok)
    if len(I) == 0: return ok
    X = P[I] + d[I] * t[I, J][:, None]; w = X - T[J, 0]
    a11 = np.einsum('ij,ij->i', e1[J], e1[J]); a12 = np.einsum('ij,ij->i', e1[J], e2[J]); a22 = np.einsum('ij,ij->i', e2[J], e2[J])
    b1 = np.einsum('ij,ij->i', w, e1[J]); b2 = np.einsum('ij,ij->i', w, e2[J]); dt = a11 * a22 - a12 * a12
    u = (a22 * b1 - a12 * b2) / dt; v = (a11 * b2 - a12 * b1) / dt
    ok[I, J] = (u > 0) & (v > 0) & (u + v < 1); return ok
def to_body(D):
    """rigid motion from the root plate's sheet frame to the standing body"""
    T = fold.pose(D['flat'], D['parent'], D['order'], D['ang'], {i: 1. for i in D['order']})
    A = np.vstack([np.c_[D['flat'][i], np.zeros(len(D['flat'][i]))] @ T[i][0].T + T[i][1] for i in D['order']]); B = np.vstack([M.v[M.f[i]] for i in D['order']])
    ca, cb = A.mean(0), B.mean(0); u, _, vt = np.linalg.svd((A - ca).T @ (B - cb)); d = np.sign(np.linalg.det(u @ vt)); R = (u @ np.diag([1, 1, d]) @ vt).T
    return R, cb - R @ ca, T
BONE_ON = 'face_front'      # the skeleton is held to this plate while the rest is folded around it
def bone_tris(D):
    from shapely import constrained_delaunay_triangles
    from shapely.geometry import box
    b = bone.bone().intersection(box(-60, 1.0, 60, 140.0))      # without the foot tabs: those go through openings (openings.py)
    R, t, T = to_body(D); c = U.name2[BONE_ON]; Rc, tc = T[c]; out = []
    for tr in constrained_delaunay_triangles(b).geoms:
        for y in (bone.Y0 - bone.T / 2, bone.Y0 + bone.T / 2):
            X = np.array([(x, y, z) for x, z in list(tr.exterior.coords)[:3]]); X = (X - t) @ R; out.append((X - tc) @ Rc)
    import parts3d as Q       # the parts on the skeleton and the display behind the window move with it
    for b in list(Q.boxes().values()) + [Q.display()[0]]:
        for X in Q.tris(b): out.append(((X - t) @ R - tc) @ Rc)
    return np.array(out), c
class Sim:
    def __init__(s, D, with_bone=True):
        s.D = D; s.T2, s.own, s.tab = tris(D); s.od = D['order']; s.pa = D['parent']; s.an = D['ang']; s.fl = D['flat']
        s.seams = D['seams']; s.nb = 0
        if with_bone:
            s.B3, c = bone_tris(D); s.nb = len(s.B3)
            s.own = np.r_[s.own, [c] * s.nb]; s.tab = np.r_[s.tab, [-2] * s.nb]
        s.kids = {i: [] for i in s.od}
        for i in s.od:
            if s.pa[i]: s.kids[s.pa[i][0]].append(i)
        # pairs never tested: same face, faces sharing a hinge or a seam vertex region, tab with the face it slides under
        n = len(s.own); fv = [set(f) for f in M.f]
        same = s.own[:, None] == s.own[None]
        s.skip = same.copy()
        hinge = {(i, s.pa[i][0]) for i in s.od if s.pa[i]}
        nf = len(M.f); H = np.zeros((nf, nf), bool)
        for a, b in hinge: H[a, b] = H[b, a] = True
        isface = s.tab == -1
        s.skip |= H[s.own][:, s.own] & isface[:, None] & isface[None]
        for k, se in enumerate(s.seams):
            a = np.nonzero(s.tab == k)[0]
            for g in [se['g']]:
                b = np.nonzero(s.own == g)[0]; s.skip[np.ix_(a, b)] = True; s.skip[np.ix_(b, a)] = True
    def subtree(s, i):
        o = [i]
        for j in o: o += s.kids[j]
        return o
    def world(s, frac, tabfold=1.0):
        P = fold.pose(s.fl, s.pa, s.od, s.an, frac)
        X = np.concatenate([s.T2, np.zeros(s.T2.shape[:2] + (1,))], 2)
        # tabs folded around their own edge (inside by 4 degrees)
        for k, se in enumerate(s.seams):
            m = s.tab[:len(s.T2)] == k; F = M.f[se['f']]; S = s.fl[se['f']]; a, b = S[F.index(se['A'])], S[F.index(se['B'])]
            if F[(F.index(se['A']) + 1) % len(F)] != se['B']: a, b = b, a
            A = np.r_[a, 0]; ax = np.r_[b - a, 0]; ax /= np.linalg.norm(ax)
            R = fold.rot(ax, math.radians(se['angle'] + 5) * tabfold); X[m] = (X[m] - A) @ R.T + A
        if s.nb: X = np.concatenate([X, s.B3])
        R = np.array([P[i][0] for i in s.own]); t = np.array([P[i][1] for i in s.own])
        return np.einsum('nij,nkj->nki', R, X) + t[:, None]
    def hits(s, W, mv=None):
        n = len(W); A = np.arange(n) if mv is None else np.nonzero(mv)[0]; B = np.arange(n) if mv is None else np.nonzero(~mv)[0]
        lo, hi = W.min(1), W.max(1); out = []
        for a, b in ((A, B), (B, A)) if mv is not None else ((A, B),):
            for e in range(3):
                h = seg_tri(W[a, e], W[a, (e + 1) % 3], W[b]) & ~s.skip[np.ix_(a, b)]
                I, J = np.nonzero(h); out += [(a[i], b[j]) for i, j in zip(I, J)]
        return out
def plan(D, steps=9, verbose=True, small_last=False, seed=None):
    s = Sim(D); frac = {i: 1. for i in s.od}
    W = s.world(frac); h0 = s.hits(W)
    bad0 = {tuple(sorted((s.own[a], s.own[b]))) for a, b in h0}
    if verbose: print('closed body: crossing plates', len(h0), [(M.name[a], M.name[b]) for a, b in bad0][:12], 'with the skeleton:', sum((s.tab[a] == -2) or (s.tab[b] == -2) for a, b in h0))
    base = {(a, b) for a, b in h0} | {(b, a) for a, b in h0}
    groups = []
    for i in s.od:
        if s.pa[i] is None or U.KIND[i] == 'L': continue
        groups.append([i] if U.KIND[i] == 'C' else [i, U.MIR[i]])
    import random; rng = random.Random(seed)
    todo = [g for g in groups]; seq = []
    size = {g[0]: sum(np.linalg.norm(body.normal(M.v[M.f[j]])) for j in s.subtree(g[0])) for g in groups}
    if seed is not None: size = {k: v * math.exp(rng.gauss(0, .8)) for k, v in size.items()}
    while todo:
        # biggest moving piece first when opening
        todo.sort(key=lambda g: size[g[0]] * (1 if small_last else -1)); best = None
        for g, last in [(g, False) for g in todo] + [(g, True) for g in todo]:
            if best is not None and best[0] == 0: break
            mv = np.isin(s.own, sum([s.subtree(i) for i in g], [])); n = 0
            f2 = dict(frac)
            for q in np.linspace(1, 0, steps)[1:]:
                for i in g: f2[i] = q
                h = [x for x in s.hits(s.world(f2), mv) if x not in base]; n += len(h)
                if n and (not last or (best is not None and n >= best[0])): break
            if n == 0: best = (0, g); break
            if last and (best is None or n < best[0]): best = (n, g)
        n, g = best
        for i in g: frac[i] = 0.
        seq.append((g, n)); todo.remove(g)
        if verbose: print(f'{len(seq):2d} open', M.name[g[0]], 'hits', n)
    return seq[::-1]
if __name__ == '__main__':
    D = design.make(sys.argv[1]); 
    if '--y0' in sys.argv: bone.Y0 = float(sys.argv[sys.argv.index('--y0') + 1])
    seq = plan(D, small_last='--small-last' in sys.argv, seed=int(sys.argv[sys.argv.index('--seed') + 1]) if '--seed' in sys.argv else None)
    json.dump([dict(faces=[M.name[i] for i in g], hits=n) for g, n in seq], open(sys.argv[2], 'w'), indent=0)
    print('folds with contact:', sum(n > 0 for g, n in seq))
