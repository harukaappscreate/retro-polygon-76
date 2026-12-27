"""data/paper-pattern.pdf: the same sheet as a paper model in full size. Page 1 is A3, pages 2 and 3 are the same on two sheets of A4 (or Letter). Tabs are glued, no solder.   python3 paper.py"""
import json, math, os, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.path import Path
from matplotlib.patches import PathPatch
from shapely.geometry import Polygon, box
from shapely.affinity import affine_transform
from shapely.ops import unary_union
import design, art, unfold as U
plt.rcParams['font.family'] = 'DejaVu Sans'; plt.rcParams['pdf.fonttype'] = 42
H = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(H + '/../data/figure.json')); M = J['mesh']; W, HH = M['size']; D = design.make(H + '/net.json'); o = np.array(M['faces'][0]['sheet'][0]) - np.array(D['faces'][0]['sheet'][0])
step = {n: g['step'] for g in J['fold_order'] for n in g['faces']}; F = {f['name']: Polygon(f['sheet']) for f in M['faces']}
OUT = unary_union([Polygon(f['sheet']).buffer(.06, join_style=2) for f in M['faces']] + [(Polygon(np.array(s['tab']) + o)).buffer(.06, join_style=2) for s in D['seams']]).buffer(-.05, join_style=2)      # where the scissors go
def draw(a, clip):
    def put(g, **k):
        for p in art.polys(g):
            q = []; c = []
            for r in [p.exterior, *p.interiors]: v = list(r.coords); q += v; c += [Path.MOVETO] + [Path.LINETO] * (len(v) - 2) + [Path.CLOSEPOLY]
            e = PathPatch(Path(q, c), **k); a.add_patch(e); e.set_clip_path(clip)
    line = lambda p, q, **k: a.plot([p[0], q[0]], [p[1], q[1]], **k)[0].set_clip_path(clip)
    def word(x, y, s, r=0, size=5, c='#444444', **k):
        if clip.get_path().contains_point(clip.get_patch_transform().inverted().transform((x, y))): a.text(x, y, s, fontsize=size, color=c, ha='center', va='center', rotation=r, **k)
    for s in D['seams']: put(Polygon(np.array(s['tab']) + o), fc='#e6ecee', ec='#777777', lw=.5)
    for i, f in enumerate(D['faces']):
        T = f['T']; A = [T[0, 0], T[0, 1], T[1, 0], T[1, 1], T[0, 2] + o[0], T[1, 2] + o[1]]; q = art.art(i); put(Polygon(np.array(f['sheet']) + o), fc='white', ec='none'); put(affine_transform(q['ink'], A), fc='#3a3b42', ec='none'); put(affine_transform(q['gold'], A), fc='#efbb62', ec='none')
        if f['name'] == 'face_front': c = np.array(F['face_front'].centroid.coords[0]); w = M['window'] / 2; put(box(c[0] - w, c[1] - w, c[0] + w, c[1] + w), fc='#c9d3d7', ec='black', lw=.7); word(*c, 'cut out', size=7)
        else: put(affine_transform(q['hole'], A).buffer(0), fc='#c9d3d7', ec='black', lw=.5)
    put(OUT, fc='none', ec='black', lw=.8)
    for f in M['folds']:
        a_, b = np.array(f['a']), np.array(f['b']); up = f['angle'] > 0; n = f.get('face')
        if n not in F or f.get('parent') is None: line(a_, b, color='#c0392b', lw=.5, dashes=(3, 1.6)); continue
        line(a_, b, color='#c0392b' if up else '#1f6fb0', lw=.8, dashes=(4, 1.8) if up else (1.2, 1.2)); u = (b - a_) / np.linalg.norm(b - a_); m = (a_ + b) / 2; g = np.array(F[n].centroid.coords[0]) - m; v = np.array([-u[1], u[0]]); v = v if v @ g > 0 else -v; r = math.degrees(math.atan2(u[1], u[0])); r = r + 180 if r > 90 or r <= -90 else r; word(*(m + v * 2.1), ('F' if up else 'V') + str(step[n]), r, 5, '#c0392b' if up else '#1f6fb0', bbox=dict(boxstyle='square,pad=.12', fc='white', ec='none', alpha=.85))
    for s, k in zip(M['seams'], D['seams']):
        t = np.array(k['tab']) + o; c = t.mean(0); e = t[1] - t[0]; i = max(range(4), key=lambda i: np.linalg.norm(t[(i + 1) % 4] - t[i])) if len(t) == 4 else 0; e = t[(i + 1) % len(t)] - t[i]; r = math.degrees(math.atan2(e[1], e[0])); r = r + 180 if r > 90 or r <= -90 else r; word(*c, str(s['id'] + 1), r, 5.5, 'black')
        p = np.array(s['rivets']); m = p.mean(0) if len(p) > 1 else p[0]; e = p[-1] - p[0] if len(p) > 1 else e; r = math.degrees(math.atan2(e[1], e[0])); r = r + 180 if r > 90 or r <= -90 else r; word(*m, str(s['id'] + 1), r, 5, 'black', bbox=dict(boxstyle='square,pad=.1', fc='white', ec='none', alpha=.8))
def page(w, h, pdf, view, dx, dy, title, notes, at, ruler, extra=None):
    f = plt.figure(figsize=(w / 25.4, h / 25.4)); a = f.add_axes([0, 0, 1, 1]); a.set_axis_off(); a.set_xlim(-dx, w - dx); a.set_ylim(-dy, h - dy); clip = matplotlib.patches.Rectangle((view[0], view[1]), view[2] - view[0], view[3] - view[1], fc='none', ec='none'); a.add_patch(clip); draw(a, clip)
    x, y = at; a.text(x, y, title, fontsize=12, weight='bold', va='top'); a.text(x, y - 7, notes, fontsize=7.6, va='top', linespacing=1.5); x, y = ruler; a.plot([x, x + 50], [y, y], color='black', lw=1); [a.plot([x + i, x + i], [y, y + (2.4 if i % 10 == 0 else 1.2)], color='black', lw=.6) for i in range(0, 51, 5)]; a.text(x, y - 3.4, '50 mm. If not, print again at 100 %', fontsize=6.5)
    if extra: extra(a)
    pdf.savefig(f); plt.close(f)
NOTE = '''Cut along the outer line. Cut the window out.
Red dashes: fold back (mountain). Blue dots: fold forward (valley).
Follow the numbers: F1, F2, V3 ... The same number on both sides
of the body goes at the same time. Angles: fold-order.csv
A tab goes under the plate with the same number. Glue it there.
Paper of 160 to 200 g/m2 works best. Score the folds first.'''
with PdfPages(H + '/../data/paper-pattern.pdf', metadata=dict(Title='RETRO POLYGON 76, paper pattern', Author='haruka_apps', CreationDate=None)) as pdf:
    page(297, 420, pdf, (-1, -1, W + 1, HH + 1), 8, 30, 'RETRO POLYGON 76', NOTE.replace('on both sides\nof', 'on both\nsides of').replace('number. Glue', 'number.\nGlue'), (W + 8, 386), (W + 12, 300))
    cut = 227.0; lap = 6.0; k = lambda y0, y1: (-1, y0, W + 1, y1)          # through the neck, where the sheet is narrow
    mark = lambda y, t: (lambda a: (a.plot([52, 139], [y, y], color='#1f6fb0', lw=.6, dashes=(6, 2)), a.text(142, y, t, fontsize=6.5, color='#1f6fb0', va='center')))
    page(210, 297, pdf, k(-1, cut + lap), 9.4, 14, 'RETRO POLYGON 76, lower part', NOTE, (0, 279), (128, 272), mark(cut, 'Glue the other part here'))
    page(210, 297, pdf, k(cut, HH + 1), 9.4, 14 - cut + 8, 'RETRO POLYGON 76, upper part', 'Cut along the blue line, and glue this part over the strip\nat the neck of the lower part, so that the lines meet.', (0, HH + 74), (128, HH + 67), mark(cut, 'Cut here'))
