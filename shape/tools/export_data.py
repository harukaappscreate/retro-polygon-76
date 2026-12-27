"""Writes data/: DXF for the three boards, one JSON with every number, the folding order, the closed body as OBJ."""
import json, math, os, sys, csv, numpy as np, ezdxf
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity
import design, art, body, bone, bonetex, parts3d, wires, unfold as U
M = U.M; H = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, '..', 'data'); os.makedirs(OUT, exist_ok=True)
D = design.make(os.path.join(H, 'net.json')); SH = {(a, c): v for a, c, v in json.load(open(os.path.join(H, 'shift.json')))}; R = wires.build(D, SH)
assert not wires.crossings(R, D), 'wires touch'
order = json.load(open(os.path.join(H, 'order.json'))); F = D['faces']; ix = {f['name']: i for i, f in enumerate(F)}
out = design.outline(D); lo = np.array(out.bounds[:2]); O = lambda p: np.asarray(p, float) - lo      # origin: lower left corner of the sheet
W, Ht = np.array(out.bounds[2:]) - lo
mv = lambda g: affinity.translate(g, -lo[0], -lo[1])
def doc(layers):
    d = ezdxf.new('R2010'); d.units = 4
    for n, c in layers: d.layers.add(n, color=c)
    return d, d.modelspace()
def ring(ms, c, layer): ms.add_lwpolyline([tuple(np.round(p[:2], 4)) for p in list(c)[:-1]], close=True, dxfattribs=dict(layer=layer))
def area(ms, g, layer):
    for p in art.polys(g):
        ring(ms, p.exterior.coords, layer)
        for r in p.interiors: ring(ms, r.coords, layer)
# ---- mesh board (flexible), seen from the printed side -------------------------------------------------
d, ms = doc([('EDGE', 7), ('FOLD', 1), ('BEND_ZONE', 8), ('GOLD_F_MASK', 2), ('INK_F_SILK', 5), ('RIVET_PTH', 3), ('TAB_PAD_F_MASK', 30), ('SOUND_NPTH', 4), ('LOOP_B_CU', 6), ('WIRES_B_CU', 140), ('TOUCH_CU', 40), ('TOUCH_VIA', 1), ('TONGUE_STIFFENER', 9)])
cut = out
ff = ix['face_front']; win = design.to_sheet(D, ff, design.window()); cut = cut.difference(win)
sl = design.slits()
for n, p in sl.items(): cut = cut.difference(design.to_sheet(D, ix[n], p))
cut = mv(cut); assert cut.geom_type == 'Polygon'; area(ms, cut, 'EDGE')
folds, zones = [], []
def hinge(face, a, b):
    f = M.f[face]; return D['flat'][face][f.index(a)], D['flat'][face][f.index(b)]
for i, f in enumerate(F):
    if f['parent']:
        a, b = hinge(i, *f['parent'][1]); folds.append(dict(face=f['name'], parent=F[f['parent'][0]]['name'], a=O(a), b=O(b), angle=f['angle']))
for s in D['seams']:
    a, b = hinge(s['f'], s['A'], s['B']); u0, u1 = s['u']; a, b = a + (b - a) * u0, a + (b - a) * u1
    folds.append(dict(tab_of=F[s['f']]['name'], under=F[s['g']]['name'], a=O(a), b=O(b), angle=s['angle']))
for f in folds:
    ms.add_line(tuple(f['a']), tuple(f['b']), dxfattribs=dict(layer='FOLD')); f['zone'] = max(.4, design.R_BEND * math.radians(abs(f['angle'])))
    ring(ms, LineString([f['a'], f['b']]).buffer(f['zone'] / 2, cap_style=2).exterior.coords, 'BEND_ZONE')
gold, ink, npth = [], [], []
for i, f in enumerate(F):
    a = art.art(i); pads = unary_union([Point(p).buffer(design.PAD / 2 + .3) for s in D['seams'] if s['g'] == i for p in s['on_g']] or [Polygon()])
    g, k = design.to_sheet(D, i, a['gold']).difference(pads), design.to_sheet(D, i, a['ink']).difference(pads)
    gold.append(g); ink.append(k); area(ms, mv(g), 'GOLD_F_MASK'); area(ms, mv(k), 'INK_F_SILK')
    if f['name'] == 'back':
        for p in art.polys(design.to_sheet(D, i, a['hole'])): npth.append(O(p.centroid.coords[0]))
wl = unary_union([LineString([O(q) for q in w['pts']]) for w in R['wires']]); closed = [p for p in npth if wl.distance(Point(p)) < 1.1]; npth = [p for p in npth if wl.distance(Point(p)) >= 1.1]      # no hole where a wire passes
for p in npth: ms.add_circle(tuple(p), .6, dxfattribs=dict(layer='SOUND_NPTH'))
for s in D['seams']:
    for p in s['on_g']: ms.add_circle(tuple(O(p)), design.HOLE / 2, dxfattribs=dict(layer='RIVET_PTH')); ms.add_circle(tuple(O(p)), design.PAD / 2, dxfattribs=dict(layer='RIVET_PTH'))
    for p in s['on_tab']: ms.add_circle(tuple(O(p)), s['rad'], dxfattribs=dict(layer='TAB_PAD_F_MASK'))
for p in R['pieces']: ms.add_lwpolyline([tuple(O(q)) for q in p], dxfattribs=dict(layer='LOOP_B_CU'))
for w in R['wires']: ms.add_lwpolyline([tuple(O(q)) for q in w['pts']], dxfattribs=dict(layer='WIRES_B_CU'))
touch = {}
for w in R['wires']:
    if w['kind'] == 'touch':
        g = unary_union([gold[ix[n]] for n in w['isl']]); 
        if w['name'] == 'heart': g = max(art.polys(gold[ix['belly']]), key=lambda p: p.area)
        touch[w['name']] = g; area(ms, mv(g), 'TOUCH_CU'); ms.add_circle(tuple(O(w['via'])), .3, dxfattribs=dict(layer='TOUCH_VIA'))
tw, tl = design.TONGUE; tip = design.to_sheet(D, ff, box(-tw / 2, art.WIN / 2 - tl, tw / 2, art.WIN / 2 - tl + 7)); area(ms, mv(tip), 'TONGUE_STIFFENER')
d.saveas(os.path.join(OUT, 'mesh.dxf'))
# ---- skeleton and floor (rigid) --------------------------------------------------------------------------
b = bone.bone(); bz = -bone.T - 1.0
d2, m2 = doc([('EDGE', 7), ('PARTS_F', 3), ('BONES_F_SILK', 5), ('EAR_EDGE', 7), ('EAR_GOLD_F_B', 2), ('FOOT_PADS_F_B', 30), ('SPEAKER_B', 4)])
area(m2, b, 'EDGE')
for n, x, z, w, h, c in bonetex.PARTS: ring(m2, box(x - w / 2, z - h / 2, x + w / 2, z + h / 2).exterior.coords, 'PARTS_F'); m2.add_text(n, height=1.6, dxfattribs=dict(layer='PARTS_F')).set_placement((x - w / 2, z + h / 2 + .4))
area(m2, bonetex.bones(b), 'BONES_F_SILK'); area(m2, bonetex.ears(), 'EAR_GOLD_F_B'); area(m2, bonetex.both(bone.ear()[0]), 'EAR_EDGE'); m2.add_circle((0, 53.5), 14, dxfattribs=dict(layer='SPEAKER_B'))
FOOT = {('L', -1): ('5V', '5V', 'GND', 'GND'), ('R', 1): ('D+', 'D-', 'BOOT', 'EN')}
feet = []
for (sd, sg), nets in FOOT.items():
    for j, dx in enumerate((-1.9, 1.9)):
        x = sg * 12 + dx; ring(m2, box(x - 1.0, bz, x + 1.0, -.2).exterior.coords, 'FOOT_PADS_F_B'); feet.append(dict(foot=sd, x=x, front=nets[j], back=nets[2 + j]))
d2.saveas(os.path.join(OUT, 'bone.dxf'))
FL = dict(x0=-60., x1=60., y0=-40., y1=32.); d3, m3 = doc([('EDGE', 7), ('WHITE_F_SILK', 5), ('SLOT_NPTH', 1), ('FOOT_PADS_B', 30), ('SOLE', 8), ('PARTS_F', 3)])
ring(m3, box(FL['x0'], FL['y0'], FL['x1'], FL['y1']).buffer(-1.5).buffer(1.5).exterior.coords, 'EDGE')
for i in range(-5, 5):
    for j in range(-3, 3):
        if (i + j) % 2 == 0: ring(m3, box(i * 12 + .15, j * 12 - 4 + .15, i * 12 + 11.85, j * 12 + 8 - .15).exterior.coords, 'WHITE_F_SILK')
for s in (-1, 1):
    ring(m3, box(s * 12 - 3.2, bone.Y0 - 1.0, s * 12 + 3.2, bone.Y0 + 1.0).exterior.coords, 'SLOT_NPTH')
    for dx in (-1.9, 1.9):
        for sy in (-1, 1): y = bone.Y0 + sy * 2.5; ring(m3, box(s * 12 + dx - 1.0, y - 1.3, s * 12 + dx + 1.0, y + 1.3).exterior.coords, 'FOOT_PADS_B')
    ring(m3, [(*M.v[v][:2],) for v in M.f[ix['sole_' + ('R' if s > 0 else 'L')]]] + [tuple(M.v[M.f[ix['sole_' + ('R' if s > 0 else 'L')]][0]][:2])], 'SOLE')
FLOOR_PARTS = [('J1 USB-C', 0, 28.6, 8.9, 7.4), ('SW1 BOOT', 22, 27.5, 6, 4), ('SW2 EN', 33, 27.5, 6, 4), ('F1', -14, 27.5, 4.6, 3.2), ('U1 ESD', -21, 27.5, 3, 3), ('D1 TVS', -27, 27.5, 3.6, 2.6)]
for n, x, y, w, h in FLOOR_PARTS: ring(m3, box(x - w / 2, y - h / 2, x + w / 2, y + h / 2).exterior.coords, 'PARTS_F')
d3.saveas(os.path.join(OUT, 'floor.dxf'))
# ---- everything as numbers -----------------------------------------------------------------------------------
r = lambda a, n=3: np.round(np.asarray(a, float), n).tolist()
J = dict(units='mm', name='RETRO POLYGON 76 (working title)',
    mesh=dict(size=r([W, Ht], 2), thickness=design.T_FLEX, bend_radius=design.R_BEND, origin='lower left corner of the sheet, seen from the printed side (F), y up',
        faces=[dict(name=f['name'], part=f['part'], sheet=r(O(f['sheet'])), body=r(M.v[f['v']]), parent=F[f['parent'][0]]['name'] if f['parent'] else None, angle=round(f['angle'], 2)) for f in F],
        folds=[dict((k, r(v) if k in 'ab' else round(v, 2) if isinstance(v, float) else v) for k, v in f.items()) for f in folds],
        seams=[dict(id=k, tab_on=F[s['f']]['name'], over=F[s['g']]['name'], length=round(s['len'], 2), angle=round(s['angle'], 1), tab_depth=s['d'], rivets=r([O(p) for p in s['on_g']]), tab_pads=r([O(p) for p in s['on_tab']]), tab_pad_d=round(2 * s['rad'], 2), link=next((i for i, l in enumerate(R['links']) if any(q['k'] == k for q in l)), None)) for k, s in enumerate(D['seams'])],
        rivet=dict(hole=design.HOLE, pad=design.PAD, tab_pad_max=design.TABPAD), window=art.WIN, tongue=dict(width=tw, length=tl, pitch=.5, pins=28),
        links=[[int(s['k']) for s in l] for l in R['links']], loop_cut=r(O(R['cut'])),
        pins=[dict(pin=p, net=n, x=round(6.75 - .5 * (p - 1), 2)) for p, n in [(1, 'GND')] + [(w['pin'] + 1, w['name']) for w in sorted(R['wires'], key=lambda w: w['pin'])] + [(28, 'GND')]],
        touch={w['name']: dict(via=r(O(w['via'])), faces=w['isl'], gold_mm2=round(touch[w['name']].area, 0)) for w in R['wires'] if w['kind'] == 'touch'}, sound_holes=r(npth), sound_closed=r(closed)),
    bone=dict(thickness=bone.T, plane_y=bone.Y0, outline=r(b.exterior.coords, 2), parts=[dict(name=p[0], x=p[1], z=p[2], w=p[3], h=p[4], height=parts3d.HEIGHT[p[0]]) for p in bonetex.PARTS], feet=feet, speaker=dict(x=0, z=53.5, d=28, side='back', height=5.2), display=dict(zip(('x0', 'x1', 'y0', 'y1', 'z0', 'z1'), r(parts3d.display()[0], 2)))),
    ear=dict(thickness=bone.T, plane_y=bone.EAR_Y, right=r(bone.ear()[0].exterior.coords, 2), tab=r(bone.ear()[2].exterior.coords, 2), note='two pieces, left one mirrored; pushed in from outside, soldered to the gold of crown_side'),
    floor=dict(thickness=1.6, rect=FL, parts=[dict(name=p[0], x=p[1], y=p[2], w=p[3], h=p[4]) for p in FLOOR_PARTS], slots=[dict(x=s * 12, y=bone.Y0, w=6.4, h=2.0) for s in (-1, 1)]),
    fold_order=[dict(step=k + 1, faces=o['faces'], angle=round(F[ix[o['faces'][0]]]['angle'], 1)) for k, o in enumerate(order)])
# when can a seam be soldered?  when every fold on the way from one of its plates to the other has been made
par = {f['name']: f['parent'] for f in J['mesh']['faces']}; when = {n: o['step'] for o in J['fold_order'] for n in o['faces']}
def way(n):
    o = []
    while par[n]: o.append(n); n = par[n]
    return o
for s in J['mesh']['seams']:
    a, b_ = set(way(s['tab_on'])), set(way(s['over'])); s['closes_after_step'] = max(when[n] for n in a ^ b_)
with open(os.path.join(OUT, 'seams.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['closes_after_step', 'seam', 'tab_on', 'slides_under', 'rivets', 'link', 'angle_deg'])
    for s in sorted(J['mesh']['seams'], key=lambda s: (s['closes_after_step'], s['id'])): w.writerow([s['closes_after_step'], s['id'] + 1, s['tab_on'], s['over'], len(s['rivets']), '' if s['link'] is None else s['link'] + 1, s['angle']])
json.dump(J, open(os.path.join(OUT, 'figure.json'), 'w'), indent=1)
with open(os.path.join(OUT, 'fold-order.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['step', 'fold', 'joins', 'angle_deg'])
    for o in J['fold_order']: w.writerow([o['step'], ' + '.join(o['faces']), F[F[ix[o['faces'][0]]]['parent'][0]]['name'], o['angle']])
with open(os.path.join(OUT, 'body.obj'), 'w') as f:
    f.write('# closed body, mm, front is -y\n'); [f.write('v %.4f %.4f %.4f\n' % tuple(v)) for v in M.v]; [f.write('g %s\nf %s\n' % (M.name[i], ' '.join(str(v + 1) for v in q))) for i, q in enumerate(M.f)]
if __name__ == '__main__':
    gA = unary_union(gold).area + sum(len(s['on_g']) * math.pi * .81 + len(s['on_tab']) * math.pi * s['rad'] ** 2 for s in D['seams'])
    print('sheet', round(W, 1), 'x', round(Ht, 1), 'mm, area', round(cut.area / 100, 1), 'cm2, gold', round(gA / 100, 1), 'cm2 =', round(100 * gA / cut.area, 1), '%')
    print('folds', sum('face' in f for f in folds), 'tabs', sum('tab_of' in f for f in folds), 'rivets', sum(len(s['riv']) for s in D['seams']), 'widest bend zone', round(max(f['zone'] for f in folds), 2))
    print('bone', [round(v, 1) for v in b.bounds], 'pins', len(J['mesh']['pins']), J['mesh']['touch'])
