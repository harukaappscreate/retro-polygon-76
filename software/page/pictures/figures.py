#!/usr/bin/env python3
"""Two drawings for the README: python3 figures.py OUT_FOLDER     (needs matplotlib, Pillow, shapely, cargo)
line.png: how an edge becomes a wire, and the real line of the board in its 15 links. faces.png: one face in four generations, drawn by the program of the figure.
Copyright (c) 2026 haruka_apps. MIT License."""
import json, os, subprocess, sys, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon as Poly, FancyArrowPatch
from PIL import Image
OUT = os.path.abspath(sys.argv[1]); HERE = os.path.dirname(os.path.abspath(__file__)); INK, PAPER, FILM, GOLD, SOFT, TIN = '#1d2226', '#dfe6e8', '#f4f1ea', '#d79a3a', '#b9c6cb', '#8f989c'; plt.rcParams['font.family'] = 'DejaVu Sans'; plt.rcParams['font.size'] = 11
f = plt.figure(figsize=(9, 5.6), dpi=200, facecolor=PAPER); L = f.add_axes([0, 0, .5, 1]); L.set_xlim(0, 90); L.set_ylim(0, 112); L.axis('off')
say = lambda ax, x, y, s, size=10, w='normal', c=INK, ha='left': ax.text(x, y, s, fontsize=size, weight=w, color=c, ha=ha, va='center', linespacing=1.45, zorder=30)
say(L, 5, 106, 'An edge is a switch', 14, 'bold')
def edge(y, done):
    L.add_patch(Rectangle((8, y), 74, 15, fc=FILM, ec=INK, lw=1.1, zorder=5))                                    # the plate with two rivets
    if not done: L.add_patch(Poly([(14, y - 14), (76, y - 14), (80, y - 24), (10, y - 24)], fc=FILM, ec=INK, lw=1.1, zorder=5)); L.add_patch(Rectangle((24, y - 20), 42, 2.6, fc=GOLD, zorder=6)); [L.add_patch(Circle((x, y - 18.7), 3, fc=GOLD, zorder=7)) for x in (24, 66)]
    else: L.add_patch(Rectangle((24, y + 3.2), 42, 2.6, fc=GOLD, alpha=.55, zorder=6))
    for a, b in ((8, 24), (66, 82)): L.plot([a, b], [y + 4.5, y + 4.5], color=GOLD, lw=4, zorder=8, solid_capstyle='butt')
    for x in (24, 66): L.add_patch(Circle((x, y + 4.5), 3.2, fc=TIN if done else GOLD, ec=INK if done else GOLD, lw=.8, zorder=9)); (None if done else L.add_patch(Circle((x, y + 4.5), 1.7, fc=PAPER, zorder=10))); (L.add_patch(Circle((x - .8, y + 5.4), .9, fc='#e9eef0', zorder=11)) if done else None)
edge(78, False); say(L, 45, 89.5, 'plate with two holes: the wire is cut here', 8.8, ha='center'); say(L, 45, 49.6, 'tab of the next plate, with a golden bridge', 8.8, ha='center')
for x in (24, 66): L.add_patch(FancyArrowPatch((x, 63.5), (x, 76.5), arrowstyle='-|>', mutation_scale=11, color=INK, lw=1.3, zorder=20))
say(L, 5, 40.5, 'The tab goes under the plate, two drops of solder', 10.5); edge(18, True); say(L, 45, 29.4, 'edge closed, wire closed', 8.8, ha='center'); say(L, 5, 9, '72 such edges sit on one long wire.', 10.5)
# the real sheet
J = json.load(open(HERE + '/../model.json')); W, H = J['sheet']; A = f.add_axes([.5, .015, .5, .885]); A.set_aspect('equal'); A.axis('off'); sys.path.insert(0, HERE + '/../../../hardware/tools'); os.chdir(HERE + '/../../../hardware/tools'); import design_skin as K
A.add_patch(Poly([(x, H - y) for x, y in K.polys('EDGE')[0]], fc=FILM, ec=SOFT, lw=.8)); [A.add_patch(Poly([(x, H - y) for x, y in r], fc=PAPER, ec=SOFT, lw=.8)) for r in K.polys('EDGE')[1:]]
P = ['#c1571f', '#2d6f8e', '#6f8f2f', '#8a4f8f', '#b98a1f']
for _, k, *p in J['line']: A.plot(p[::2], p[1::2], color=P[k % 5], lw=2.1, solid_capstyle='round', zorder=6)
for i, l in enumerate(J['links']):
    c = np.mean([[*K.RV[(k, 0)]] for k in l], 0) * (1, -1) + (0, H); m = K.RV[(l[len(l) // 2], 0)]; A.text(m[0], H - m[1], str(i + 1), fontsize=8.5, weight='bold', color='white', ha='center', va='center', zorder=20, bbox=dict(boxstyle='circle,pad=.22', fc=P[i % 5], ec='white', lw=.8))
A.set_xlim(-6, W + 6); A.set_ylim(-4, H + 4); f.text(.75, .946, 'The wire of this board, in its 15 links', fontsize=11.5, ha='center', va='center', color=INK)
f.savefig(OUT + '/line.png', facecolor=PAPER); Image.open(OUT + '/line.png').convert('RGB').quantize(128).save(OUT + '/line.png', optimize=True)
# four faces, their dots as they are
n = 320; I = Image.new('RGB', (4 * n + 5 * 20, n + 40), PAPER)
for i, g in enumerate((8, 16, 32, 64)):
    s = subprocess.run(['cargo', 'run', '-q', '--release', '-p', 'polygon-figure', '--example', 'face', '--', str(g), '0', '0', '0', '0', 'Calm'], cwd=HERE + '/../..', capture_output=True, text=True).stdout.strip(); I.paste(Image.frombytes('RGB', (g, g), bytes.fromhex(s)).resize((n, n), Image.NEAREST), (20 + i * (n + 20), 20))
I.quantize(256).save(OUT + '/faces.png', optimize=True); [print(p, os.path.getsize(f'{OUT}/{p}') // 1024, 'KB') for p in ('line.png', 'faces.png')]
