# Everything that the page needs to know about the shape, in one file: python3 make_model.py   ->  model.json
# It reads ../../shape (the figure and the order of its folds) and ../../hardware/tools (where the pieces lie on the rigid panel, and its parts).
# Copyright (c) 2026 haruka_apps. MIT License.
import json, math, os, sys, numpy as np
here = os.path.dirname(os.path.abspath(__file__)); S = here + '/../../shape'; sys.path += [S + '/tools', here + '/../../hardware/tools']; os.chdir(S + '/tools')
import design as shape, unfold as U
from shapely.geometry import Polygon, LineString, Point
from shapely.strtree import STRtree
D = shape.make('net.json'); M = U.M; J = json.load(open(S + '/data/figure.json')); ME = J['mesh']; o = np.array(ME['faces'][0]['sheet'][0]) - np.array(D['faces'][0]['sheet'][0]); W, H = ME['size']      # the sheet begins at its lower left corner
del sys.modules['design']; sys.path.remove(S + '/tools'); import design as rigid, design_skin as skin, layout as Y       # the tools of the boards have a design.py of their own
r = lambda x, n=2: [round(float(v), n) for v in np.array(x).ravel()]; sh = lambda p: np.array(p) + o
def edge(i, A, B):                                                       # a fold line, in the direction of the outline
    F = M.f[i]; a, b = F.index(A), F.index(B); P, Q = sh(D['flat'][i][a]), sh(D['flat'][i][b]); return r([Q, P] if F[(a + 1) % len(F)] != B else [P, Q], 3)
faces = []
for i, f in enumerate(D['faces']):
    q = dict(n=f['name'], s=r(sh(f['sheet']), 3)); assert np.allclose(sh(f['sheet']), ME['faces'][i]['sheet'], atol=.002) and ME['faces'][i]['name'] == f['name']
    if f['parent']: p, (a, b) = f['parent']; q.update(par=p, h=edge(p, a, b), a=round(math.radians(f['angle']), 5))
    faces.append(q)
tabs = [dict(f=s['f'], g=s['g'], s=r(sh(s['tab'])), h=edge(s['f'], s['A'], s['B']), a=round(math.radians(s['angle'] + 5), 5), r=[r(sh(p)) for p in s['on_g']]) for s in D['seams']]
name = {f['name']: i for i, f in enumerate(D['faces'])}; seq = [[name[n] for n in g['faces']] for g in json.load(open(S + '/tools/order.json'))]; anchor = name['face_front']
# the line along the edges, cut at every fold: [plate, link, x, y, x, y ...]. A tap ends a link
link = {k: i for i, l in enumerate(ME['links']) for k in l}; P = [Polygon(f['sheet']) for f in ME['faces']]; line = []
for i, l in enumerate(skin.LOOP):
    ks = [k for k, _ in skin.hole(i)] or [min(skin.RV, key=lambda q: min(math.dist(skin.RV[q], l[0]), math.dist(skin.RV[q], l[-1])))[0]]; L = LineString([(x, H - y) for x, y in l])
    a, b = link.get(ks[0], 0), link.get(ks[-1], 0); parts = [(a, L)]
    if a != b: parts = [(a, None), (b, None)]; m = L.length / 2; from shapely.ops import substring; first = min(L.project(Point(*[(x, H - y) for x, y in [skin.RV[k_]]][0])) for k_ in skin.RV if k_[0] == ks[0] and k_ in skin.hole(i)); parts = [(a if first < m else b, substring(L, 0, m)), (b if first < m else a, substring(L, m, L.length))]
    for k, g in parts:
        for j, p in enumerate(P):
            c = g.intersection(p)
            for q in getattr(c, 'geoms', [c]):
                if q.geom_type == 'LineString' and q.length > .2: line.append([j, k, *r(q.simplify(.05).coords)])
ring = lambda g: r(list(g.exterior.coords)[:-1])
board = lambda n: dict(e=ring(Y.PC[n]['g'].simplify(.02)), h=[ring(s) for s in (Y.SLOTS if n == 'floor' else [])], o=r([Y.PC[n]['ox'], Y.PC[n]['oy']], 3))
SIZE = dict(R=(1.6, .8, .45), C=(1.6, .8, .8), S3=(25.5, 18, 3.1), FPC=(18.9, 2.3, 3.9), USB=(8.94, 7.3, 3.2), F=(4.5, 3.2, 1.2), DP=(3.6, 1.8, 1), TACT=(4.5, 4.5, 2), RN=(2, 1, .45), Q=(2.9, 1.3, 1.1)); IC = {'USBLC6': (2.9, 1.6, 1.2), 'AP2112': (2.9, 1.6, 1.2), 'TCA9555': (4.4, 7.8, 1.1), 'MAX98357': (3, 3, .75), 'BMA456': (2, 2, .65)}; parts = dict(bone=[], floor=[])
for p in rigid.PARTS:
    if p['nobom']: continue
    a, b, c = next(v for k, v in IC.items() if p['mpn'].startswith(k)) if p['kind'] == 'IC' else SIZE[p['kind']]; a, b = (2.0, 1.25) if '0805' in p['fp'] else (a, b); c = 1.25 if '0805' in p['fp'] else c
    if p['rot'] % 180 and p['kind'] != 'S3': a, b = b, a
    parts[p['on']].append([p['kind'], *r(p['xy']), a, b, c])
B = J['bone']; tw = ME['tongue']; wy = max((Polygon(g) for g in skin.polys('EDGE')[1:]), key=lambda g: g.area).bounds
cut = [round(skin.TIP[0] - tw['width'] / 2, 3), round(wy[3] - tw['length'], 3), tw['width'], tw['length']]
out = dict(sheet=[W, H], faces=faces, tabs=tabs, order=[int(i) for i in D['order']], seq=seq, anchor=anchor, anchor3=[r(p, 3) for p in M.v[M.f[anchor]]], links=ME['links'], line=line, openings=[r(g) for g in ([wy[0], wy[1], wy[2], wy[1], wy[2], wy[3], wy[0], wy[3]], *[np.array(g) for g in skin.polys('EDGE')[1:] if Polygon(g).area < 100])],
    tongue=dict(cut=cut, root=[round(skin.TIP[0], 3), round(H - wy[3], 3)]), panel=[Y.W, Y.H], T=1.6, bone=dict(y=B['plane_y'], **board('bone')), ears=[board('ear L'), board('ear R')], ear_y=J['ear']['plane_y'], floor=board('floor'), parts=parts, speaker=B['speaker'], display=B['display'])
json.dump(out, open(here + '/model.json', 'w'), separators=(',', ':')); print('model.json', os.path.getsize(here + '/model.json') // 1024, 'KB', len(faces), 'plates', len(tabs), 'tabs', len(line), 'pieces of the line')
