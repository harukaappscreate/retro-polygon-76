"""Folding the net: every face is a stiff plate, every fold a hinge. Finds an order without collisions."""
import numpy as np, math, json, sys
import unfold as U, body
M = U.M

def full_tree(tree, root):
    """whole figure (both sides): parent, hinge, angle for every face; flat 2D shape of every face"""
    c, inf, P, par, order, ch, sgn = U.cost(tree, root, full=True)
    flat = {}; parent = {}; ordr = []
    for i in order:
        flat[i] = np.array(P[i]); parent[i] = None if par[i] is None else (par[i][0], par[i][1])
        ordr.append(i)
        if U.KIND[i] == 'R':
            j = U.MIR[i]
            # mirror: vertex order of the L face is the reverse of the R face, matched through the 3D mirror
            Q = {}
            for v, q in zip(M.f[i], P[i]): Q[tuple(np.round(M.v[v] * [-1, 1, 1], 3) + 0.0)] = q * [-1, 1]
            flat[j] = np.array([Q[tuple(np.round(M.v[v], 3) + 0.0)] for v in M.f[j]])
            pi, (a, b), _ = par[i]
            mv = {}
            for v in (a, b):
                k = tuple(np.round(M.v[v] * [-1, 1, 1], 3) + 0.0)
                mv[v] = M.idx[tuple(round(float(x), 4) + 0.0 for x in (M.v[v] * [-1, 1, 1]))]
            parent[j] = (U.MIR[pi] if U.KIND[pi] == 'R' else pi, (mv[a], mv[b])); ordr.append(j)
    ang = {}
    for i in ordr:
        if parent[i]: ang[i] = U.dihedral(parent[i][0], i, *parent[i][1])
    return flat, parent, ordr, ang, ch, sgn

def rot(axis, a):
    x, y, z = axis; c, s = math.cos(a), math.sin(a); C = 1 - c
    return np.array([[c+x*x*C, x*y*C-z*s, x*z*C+y*s], [y*x*C+z*s, c+y*y*C, y*z*C-x*s], [z*x*C-y*s, z*y*C+x*s, c+z*z*C]])

def pose(flat, parent, order, ang, frac):
    """frac: face -> 0..1. returns R,t per face acting on (x,y,0) of the sheet. Outside of the sheet = +z"""
    T = {}
    for i in order:
        if parent[i] is None: T[i] = (np.eye(3), np.zeros(3)); continue
        p, (a, b) = parent[i]
        f = M.f[p]; ia, ib = f.index(a), f.index(b)
        A = np.r_[flat[p][ia], 0]; B = np.r_[flat[p][ib], 0]
        if f[(ia + 1) % len(f)] != b: A, B = B, A
        ax = (B - A) / np.linalg.norm(B - A)
        R = rot(ax, ang[i] * frac[i])
        Rp, tp = T[p]
        T[i] = (Rp @ R, Rp @ (A - R @ A) + tp)
    return T

if __name__ == '__main__':
    r = json.load(open(sys.argv[1]))[int(sys.argv[2])]
    root = U.name2['back']
    fl, pa, od, an, ch, sg = full_tree(set(r['tree']), root)
    T = pose(fl, pa, od, an, {i: 1. for i in od})
    # compare with the real body: rigid fit
    A = np.vstack([np.c_[fl[i], np.zeros(len(fl[i]))] @ T[i][0].T + T[i][1] for i in od]); B = np.vstack([M.v[M.f[i]] for i in od])
    ca, cb = A.mean(0), B.mean(0); u, s, vt = np.linalg.svd((A - ca).T @ (B - cb)); d = np.sign(np.linalg.det(u @ vt)); R = (u @ np.diag([1, 1, d]) @ vt).T
    print('faces', len(od), 'largest gap after folding, mm:', np.abs((A - ca) @ R.T + cb - B).max())
