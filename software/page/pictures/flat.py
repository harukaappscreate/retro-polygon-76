#!/usr/bin/env python3
"""The flat boards for the README, from the Gerber files: python3 flat.py FOLDER_OF_MAKE_TEXTURES OUT_FOLDER     (needs opencv, shapely). Copyright (c) 2026 haruka_apps. MIT License."""
import json, os, sys, cv2, numpy as np
IN, OUT = (os.path.abspath(p) for p in sys.argv[1:3]); CUT = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/../model.json'))['tongue']['cut']; os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/../../../hardware/tools'); sys.path.insert(0, '.')
import layout as Y, design_skin as K
BG = np.array([62, 54, 44.]); LOOK = dict(skin=((226, 232, 236), (34, 28, 27), (206, 219, 226)), bones=((38, 34, 31), (222, 232, 236), (50, 44, 40))); GOLD = np.array([84, 176, 226.])
def board(kind, side, W, H, rings, holes, width):
    i = cv2.imread(f'{IN}/{kind}_{side}.webp', -1)
    if kind == 'skin':                                                       # the page draws the tongue by itself; here it goes back into the window
        t = cv2.imread(f'{IN}/tongue_{side}.webp', -1); k = i.shape[1] / W; x, y, tw, th = CUT; a, b, c, d = (int(round(v * k)) for v in (x, y, x + tw, y + th)); i[b:d, a:c] = cv2.merge([*cv2.split(cv2.resize(t[:, :, :3], (c - a, d - b), interpolation=cv2.INTER_AREA)), np.full((d - b, c - a), 255, np.uint8)])
    g, s, u = i[:, :, 0] / 255, i[:, :, 1] / 255, i[:, :, 2] / 255 ; a = (i[:, :, 3] if i.shape[2] == 4 else np.full(i.shape[:2], 255, np.uint8)) / 255; h, w = g.shape; film, ink, cu = (np.array(c, float) for c in LOOK[kind])
    m = np.zeros((h, w), np.uint8); q = lambda r: np.round(np.array(r) * (w / W, h / H) * 16).astype(np.int32)
    for r in rings: cv2.fillPoly(m, [q(r)], 255, cv2.LINE_AA, 4)
    for r in holes: cv2.fillPoly(m, [q(r)], 0, cv2.LINE_AA, 4)
    x = lambda v: v[..., None]; o = film + (cu - film) * x(u); o += (ink - o) * x(s); o += (GOLD - o) * x(g); a = a * m / 255; o = o * x(a) + BG * (1 - x(a)); o = o[:, ::-1] if side == 'b' else o
    o = cv2.copyMakeBorder(o, 50, 50, 50, 50, cv2.BORDER_CONSTANT, value=BG.tolist()); o = cv2.resize(o, (width, round(o.shape[0] * width / o.shape[1])), interpolation=cv2.INTER_AREA); n = f'{kind}_{dict(f="front", b="back")[side]}.jpg'; cv2.imwrite(f'{OUT}/{n}', o, [1, 90]); print(n, o.shape)
E_ = K.polys('EDGE'); R = [list(r.exterior.coords) for r in Y.rings()]
for s in 'fb': board('skin', s, K.W, K.H, E_[:1], [r for r in E_[1:]], 1100); board('bones', s, Y.W, Y.H, R[:1], R[1:], 900)
