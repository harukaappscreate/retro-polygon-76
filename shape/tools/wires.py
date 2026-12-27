"""Wires of the mesh board. One line walks around the outline of the sheet and passes every seam (that is how the figure knows
what is closed). It is cut open at one place. 16 taps on it make 15 links; they and one wire for each golden touch area run inward to
the tongue that is cut out of the window.
Nothing crosses: the wires keep the order in which they meet the outline."""
import json, sys, math, numpy as np
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, substring
import design, art, unfold as U, body
M = U.M
INSET = 1.25
NTAP = 16
NLINK = NTAP - 1
TONGUE_W, PITCH = 14.0, .5
GAP, SIDE = .40, .22       # wires beside the window: distance from the window, pitch (0.10 wide, 0.12 apart)
TOUCH = {'crown': ('crown', 'top'), 'glove_R': ('glove', 'tip'), 'glove_L': ('glove', 'tip'), 'boot_R': ('boot_front', 'boot_out'), 'boot_L': ('boot_front', 'boot_out'), 'heart': ('belly',)}

CACHE = {}
def via_spot(D, i, p, biggest=False):
    """where a touch wire comes up to its gold: under the gold, 1.5 mm and more from every bend, clear of the rivets, as near as possible to p"""
    F = D['faces']; flat = D['flat']; g = design.to_sheet(D, i, art.art(i)['gold']); parts = art.polys(g)
    if biggest: g = max(parts, key=lambda q: q.area)
    g = g.buffer(-.45)
    def cut(f, a, b, ang): h = M.f[f]; return LineString([flat[f][h.index(a)], flat[f][h.index(b)]]).buffer(design.R_BEND * math.radians(abs(ang)) / 2 + 1.52)
    for k, f in enumerate(F):
        if f['parent'] and (k == i or f['parent'][0] == i): g = g.difference(cut(k, *f['parent'][1], f['angle']))
    for q in D['seams']:
        if q['f'] == i: g = g.difference(cut(i, q['A'], q['B'], q['angle']))
        if q['g'] == i: g = g.difference(unary_union([Point(v).buffer(design.PAD / 2 + .6) for v in q['on_g']]))
    from shapely.ops import nearest_points
    return np.array(nearest_points(g, Point(p))[0].coords[0])
def round_openings(D, pts):
    """a wire that would run through an opening (ears, feet) goes round its nearest corner"""
    if 'open' not in CACHE: CACHE['open'] = [design.to_sheet(D, U.name2[n], p) for n, p in design.slits().items()]
    o = [np.asarray(pts[0], float)]
    for q in pts[1:]:
        p, q = o[-1], np.asarray(q, float)
        for h in CACHE['open']:
            if LineString([p, q]).distance(h) < .5:
                c = [np.array(v) for v in h.buffer(1.6, join_style=2).exterior.coords[:-1]]; c = [v for v in c if LineString([p, v, q]).distance(h) >= .5]
                if c: o.append(min(c, key=lambda v: np.linalg.norm(v - p) + np.linalg.norm(v - q)))
        o.append(q)
    return o
def build(D, shift={}):
    F = D['faces']; name = {f['name']: i for i, f in enumerate(F)}; flat = D['flat']; par = D['parent']; od = D['order']
    full = unary_union([Polygon(f['sheet']).buffer(.01, join_style=2) for f in F]).buffer(-.01, join_style=2)
    ringp = full.buffer(-INSET, join_style=2)
    if ringp.geom_type != 'Polygon': raise SystemExit('sheet too narrow for the loop')
    ring = LineString(ringp.exterior.coords); L = ring.length
    # start the ring at the tongue side: any place, it is a loop
    seams = []
    for k, s in enumerate(D['seams']):
        if len(s['riv']) < 2: continue
        p = [np.array(s['on_g'][0]), np.array(s['on_g'][-1])]; q = [ring.project(Point(x)) for x in p]
        off = max(ring.distance(Point(x)) for x in p); a, b = sorted(q)
        if b - a > L / 2: a, b = b, a + L
        seams.append(dict(k=k, a=a, b=b, off=off, part=F[s['g']]['part']))
    seams.sort(key=lambda s: s['a'])
    # 15 links with about the same number of seams, cut where the body part changes if possible
    n = len(seams); want = n / NLINK
    st = next(i for i in range(n) if seams[i]['part'] != seams[i - 1]['part']); seams = seams[st:] + seams[:st]
    for s in seams[n - st:]:
        s['a'] += L; s['b'] += L
    INF = 1e9; dp = np.full((NLINK + 1, n + 1), INF); dp[0, 0] = 0; bk = np.zeros((NLINK + 1, n + 1), int)
    for t in range(1, NLINK + 1):
        for j in range(1, n + 1):
            for i in range(max(0, j - 9), j):
                if dp[t - 1, i] >= INF: continue
                mixed = len({s['part'] for s in seams[i:j]}) - 1
                c = dp[t - 1, i] + (j - i - want) ** 2 + 6 * mixed
                if c < dp[t, j]: dp[t, j] = c; bk[t, j] = i
    cuts = [n]; t = NLINK
    while t: cuts.append(bk[t, cuts[-1]]); t -= 1
    cuts = cuts[::-1]
    links = [seams[cuts[i]:cuts[i + 1]] for i in range(NLINK)]
    # tap i sits before link i, the last one after link 14; the line is cut between the last tap and the first
    e = links[-1][-1]['b'] - L; g0 = links[0][0]['a'] - e
    taps = [links[0][0]['a'] - g0 * .25] + [(links[i - 1][-1]['b'] + links[i][0]['a']) / 2 for i in range(1, NLINK)] + [links[-1][-1]['b'] + g0 * .25]
    cutat = e + g0 * .5
    at = lambda s: np.array(ring.interpolate(s % L).coords[0])
    # copper pieces of the loop: from the end of a seam to the start of the next one
    allg = sorted(((s['a'] % L), (s['b'] % L if s['b'] % L > s['a'] % L else s['b'] % L + L)) for s in seams); pieces = []
    for i in range(n):
        a = allg[i][1]; b = allg[(i + 1) % n][0]
        while b < a - 1e-6: b += L
        if b - a > L: b -= L
        pieces.append(np.array(sub(ring, a, b, L)))
    ends = sorted(seams, key=lambda s: s['a'] % L)
    for i in range(n):      # short legs from the loop to the two rivets
        for s, first in ((ends[i], True), (ends[(i + 1) % n], False)):
            r = [np.array(D['seams'][s['k']]['on_g'][0]), np.array(D['seams'][s['k']]['on_g'][-1])]
            e = pieces[i][0] if first else pieces[i][-1]; r = min(r, key=lambda x: np.linalg.norm(x - e))
            pieces[i] = np.vstack([r, pieces[i]]) if first else np.vstack([pieces[i], r])
    # the cut: 1 mm without copper
    cp = Point(at(cutat)); k = min(range(n), key=lambda i: LineString(pieces[i]).distance(cp)); l = LineString(pieces[k]); u = l.project(cp)
    pieces[k:k + 1] = [np.array(substring(l, 0, u - .5).coords), np.array(substring(l, u + .5, l.length).coords)]
    # ---- wires inward ------------------------------------------------------
    polys = [Polygon(f['sheet']) for f in F]
    def face_of(p):
        d = [q.distance(Point(p)) for q in polys]; return int(np.argmin(d))
    kids = {i: [] for i in od}
    adj = {i: {} for i in od}
    for i in od:
        if par[i]: adj[i][par[i][0]] = par[i][1]; adj[par[i][0]][i] = par[i][1]
    root = name['face_front']; up = {root: None}; q = [root]
    for i in q:
        for j in adj[i]:
            if j not in up: up[j] = i; q.append(j)
    W = []
    for i, t in enumerate(taps): p = at(t); W.append(dict(name=f'T{i}', kind='tap', p=p, face=face_of(p), key=t % L))
    # touch areas: islands of golden faces that hang together on the sheet
    for tn, pre in TOUCH.items():
        side = tn[-2:] if tn[-2:] in ('_R', '_L') else ''
        S = {i for i in od if F[i]['name'].startswith(pre) and (not side or F[i]['name'].endswith(side))}; seen = set(); k = 0
        for i in od:
            if i in S and i not in seen:
                isl = [i]; seen.add(i)
                for x in isl:
                    for y in adj[x]:
                        if y in S and y not in seen: seen.add(y); isl.append(y)
                # the plate nearest to the display takes the wire
                dep = lambda x: 0 if up[x] is None else 1 + dep(up[x])
                f = min(isl, key=dep); c = np.array(polys[f].centroid.coords[0]); area = sum(polys[x].area for x in isl)
                W.append(dict(name=f'{tn}{"" if k == 0 else "_" + str(k + 1)}', kind='touch', p=c, face=f, isl=[F[x]['name'] for x in isl], area=area)); k += 1
    # order along the outline: a touch wire takes the place of the nearest spot of the outline that belongs to its plate
    s0 = 0.
    samp = np.linspace(0, L, 3000, endpoint=False); sf = CACHE.setdefault('sf', None) or CACHE.update(sf=[face_of(at(s)) for s in samp]) or CACHE['sf']
    for w in W:
        if w['kind'] == 'touch':
            c = [(np.linalg.norm(at(s) - w['p']), s) for s, f in zip(samp, sf) if f == w['face']]; w['key'] = min(c)[1] if c else 0; e = at(w['key']); v = w['p'] - e; w['p'] = e + v / np.linalg.norm(v) * min(1.6, np.linalg.norm(v))
    def path(w):
        o = []; i = w['face']
        while up[i] is not None: o.append((i, up[i])); i = up[i]
        return o
    dn = {i: [] for i in od}
    for i in od:
        if up[i] is not None: dn[up[i]].append(i)
    def below(c):
        o = [c]
        for x in o: o += dn[x]
        return set(o)
    lanes = {}
    for k, w in enumerate(W):
        for e in path(w): lanes.setdefault(e, []).append(k)
    pos = {}; tight = 1e9
    for (c, p), ks in lanes.items():
        va, vb = adj[c][p]; Fc = M.f[c]; A, B = flat[c][Fc.index(va)], flat[c][Fc.index(vb)]
        # the loop enters the outer part at one end of the fold and leaves it at the other: wires keep that order
        S = below(c); ins = np.array([f in S for f in sf]); n_ = len(ins); st_ = [i for i in range(n_) if ins[i] and not ins[i - 1]]
        run = lambda i: next((q for q in range(1, n_) if not ins[(i + q) % n_]), n_)
        i0 = max(st_, key=run); s_in = samp[i0]; pin = at(s_in)
        P, Q = (A, B) if np.linalg.norm(A - pin) < np.linalg.norm(B - pin) else (B, A)
        ks.sort(key=lambda k: (W[k]['key'] - s_in + 2.0) % L)
        ln = np.linalg.norm(Q - P); m = len(ks); g = min(1.0, (ln - 2 * 2.9) / max(1, m)); tight = min(tight, g)
        for j, k in enumerate(ks):
            u = ln / 2 + (j - (m - 1) / 2) * g + (shift.get((c, p), 0) if np.linalg.norm(P - A) < 1e-6 else -shift.get((c, p), 0)); pos[(c, p, k)] = P + (Q - P) / ln * u
    # tongue root: the upper edge of the window (this frame is turned round, so that the root is at the bottom)
    fr = F[root]; T = fr['T']; loc = lambda x, y: T[:, :2] @ np.array([-x, -y]) + T[:, 2]; w2 = art.WIN / 2
    invT = np.linalg.inv(T[:, :2]); toloc = lambda p: -(invT @ (np.array(p) - T[:, 2]))
    ent = []
    for k, w in enumerate(W):
        pp = path(w); e = pos[(pp[-1][0], pp[-1][1], k)] if pp else w['p']; l = toloc(e); l[0] = l[0] if abs(l[0]) > 1e-6 else 1e-6; w['entry'] = l
        ang = math.atan2(l[0], -(l[1]))            # 0 = straight below, growing to the right and round
        ent.append((ang, k))
    # below the window wires go straight up; from the sides and above they go round the nearer side
    left = sorted([k for a, k in ent if W[k]['entry'][1] > -w2 and W[k]['entry'][0] < 0], key=lambda k: math.atan2(W[k]['entry'][0], -W[k]['entry'][1]))
    right = sorted([k for a, k in ent if W[k]['entry'][1] > -w2 and W[k]['entry'][0] >= 0], key=lambda k: math.atan2(W[k]['entry'][0], -W[k]['entry'][1]))
    low = sorted([k for a, k in ent if W[k]['entry'][1] <= -w2], key=lambda k: W[k]['entry'][0])
    seq = left[::-1][::-1] + low + right; m = len(seq)
    for j, k in enumerate(seq): W[k]['pin'] = j + 1
    lay = {}
    for grp, sg in ((left, -1), (right, 1)):
        # the wire that arrives furthest up runs innermost? no: it must stay inside the others, next to the window
        for j, k in enumerate(grp if sg < 0 else grp[::-1]): lay[k] = (sg, j)
    out = []
    for k, w in enumerate(W):
        if w['kind'] == 'touch' and path(w):      # the wire starts on its own lane, somewhere under its golden plate
            e = path(w)[0]; q0 = pos[(e[0], e[1], k)]; cc = np.array(polys[w['face']].centroid.coords[0]); hv = adj[e[0]][e[1]]; Fh = M.f[e[0]]; ha, hb = flat[e[0]][Fh.index(hv[0])], flat[e[0]][Fh.index(hv[1])]; nn = np.array([-(hb - ha)[1], (hb - ha)[0]]) / np.linalg.norm(hb - ha); w['p'] = q0 + nn * (2.0 if nn @ (cc - q0) > 0 else -2.0)
        pts = [w['p']]
        if w['kind'] == 'tap':
            c = np.array(polys[w['face']].buffer(-3.2).centroid.coords[0]) if not polys[w['face']].buffer(-3.2).is_empty else np.array(polys[w['face']].centroid.coords[0]); v = c - w['p']; n0 = np.array(polys[w['face']].buffer(-4.2).exterior.interpolate(polys[w['face']].buffer(-4.2).exterior.project(Point(w['p']))).coords[0]) if polys[w['face']].buffer(-4.2).geom_type == 'Polygon' and not polys[w['face']].buffer(-4.2).is_empty else w['p'] + v / np.linalg.norm(v) * min(3, np.linalg.norm(v)); pts.append(n0)
        if w['kind'] == 'touch':
            v = via_spot(D, w['face'], w['p'], w['name'] == 'heart'); w['via'] = v
            if np.linalg.norm(v - w['p']) > .03: pts = [v] + ([] if np.linalg.norm(v - w['p']) < .8 else [w['p']])
        for e in path(w): pts.append(pos[(e[0], e[1], k)])
        x = (w['pin'] - (m + 1) / 2) * PITCH
        if k in lay:
            sg, j = lay[k]; r = w2 + GAP + j * SIDE; n_side = len(left if sg < 0 else right)
            l = w['entry']; q = []
            if l[1] > w2: q.append((sg * r if abs(l[0]) < r else l[0], r)); 
            if l[1] > w2 and abs(l[0]) < r: q = [(l[0], r), (sg * r, r)]
            elif l[1] > w2: q = [(sg * r, r)]
            else: q = [(sg * r, l[1])]
            q += [(sg * r, -(r)), (x, -(r))]
            pts += [loc(*z) for z in q]
        else: pts.append(loc(x, -(w2 + GAP + 9 * SIDE)))
        pts += [loc(x, -w2 + .5), loc(x, -w2 + 27.0)]
        w['pts'] = np.array(round_openings(D, pts)); w['hinges'] = path(w); out.append(w)
    return dict(ring=ring, L=L, seams=seams, links=links, taps=[at(t) for t in taps], pieces=pieces, wires=out, tight=tight, npins=m, cut=np.array(cp.coords[0]), singles=[k for k, s in enumerate(D['seams']) if len(s['riv']) < 2])

def sub(ring, a, b, L):
    a0 = a % L; ln = b - a
    if a0 + ln <= L: return substring(ring, a0, a0 + ln).coords
    return list(substring(ring, a0, L).coords) + list(substring(ring, 0, a0 + ln - L).coords)[1:]

def edge(D):
    if 'edge' not in CACHE:
        o = design.outline(D).difference(design.to_sheet(D, U.name2['face_front'], design.window()))
        for n, p in design.slits().items(): o = o.difference(design.to_sheet(D, U.name2[n], p))
        CACHE['edge'] = o.boundary
    return CACHE['edge']

def crossings(R, D):
    ls = [LineString(w['pts'][:-2]) for w in R['wires']]; bad = []
    for i in range(len(ls)):
        for j in range(i):
            if ls[i].distance(ls[j]) < .2: bad.append((R['wires'][i]['name'], R['wires'][j]['name'], round(ls[i].distance(ls[j]), 3)))
    for i, w in enumerate(R['wires']):
        d = ls[i].distance(edge(D))
        if d < .3: bad.append((w['name'], 'edge', round(d, 2)))
    pc = [LineString(p) for p in R['pieces'] if len(p) > 1 and LineString(p).length > .1]
    for i, w in enumerate(R['wires']):
        for p in pc:
            d = ls[i].distance(p)
            if w['kind'] == 'tap' and Point(w['p']).distance(p) < .05: 
                l2 = substring(ls[i], 1.0, ls[i].length); d = l2.distance(p)
            if d < .1: bad.append((w['name'], 'loop', round(d, 3)))
    for i, w in enumerate(R['wires']):
        for s in D['seams']:
            for p in s['on_g']:
                d = ls[i].distance(Point(p)) - design.PAD / 2
                if d < .12: bad.append((w['name'], 'rivet', round(d, 2)))
    return bad

def tune(D, log=False):
    """slide the wires along a fold where they come too near to something"""
    sh = {}; R = build(D, sh); b = crossings(R, D); up = {}
    for _ in range(4):
        if not b: break
        W = {w['name']: w for w in R['wires']}; hs = []
        for n in {x[0] for x in b}: hs += [h for h in W[n]['hinges'] if h not in hs]
        for h in hs:
            for o in (-3, -2, -1, 1, 2, 3):
                s2 = dict(sh); s2[h] = o; R2 = build(D, s2); b2 = crossings(R2, D)
                if len(b2) < len(b): sh, R, b = s2, R2, b2
            if log: print(h, len(b))
            if not b: break
    return R, b, sh

if __name__ == '__main__':
    D = design.make(sys.argv[1]); R, b, sh = tune(D, True); print('moved folds', {(M.name[a], M.name[c]): v for (a, c), v in sh.items()})
    print('loop length mm', round(R['L']), 'sensed seams', len(R['seams']), 'single-rivet seams', len(R['singles']), 'largest rivet offset from the loop', round(max(s['off'] for s in R['seams']), 2))
    for i, l in enumerate(R['links']): print(i, len(l), sorted({s['part'] for s in l}))
    json.dump([[a, c, v] for (a, c), v in sh.items()], open(sys.argv[1].replace('net', 'shift'), 'w'))
    print('pins', R['npins'], 'lane pitch at the tightest fold', round(R['tight'], 2))
    for w in R['wires']:
        if w['kind'] == 'touch': print(w['name'], w['isl'], round(w['area']))
    print('too close or crossing:', len(b), b[:12])
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 16)); 
    for f in D['faces']: ax.add_patch(plt.Polygon(f['sheet'], fc='#eee', ec='#bbb', lw=.5))
    cm = plt.cm.tab20
    for i, l in enumerate(R['links']):
        for s in l: p = D['seams'][s['k']]['on_g']; ax.plot([p[0][0], p[-1][0]], [p[0][1], p[-1][1]], '-', c=cm(i % 20), lw=3)
    for p in R['pieces']: ax.plot(p[:, 0], p[:, 1], 'k', lw=.7)
    for w in R['wires']: ax.plot(w['pts'][:, 0], w['pts'][:, 1], c='r' if w['kind'] == 'touch' else 'b', lw=.6)
    ax.set_aspect('equal'); ax.autoscale(); ax.set_axis_off(); plt.savefig('../wires.png', dpi=75, bbox_inches='tight')
