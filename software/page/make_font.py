# The 6 x 6 dot letters of the board as a font for the page: python3 make_font.py   ->  haruka_apps_6x6.woff2   (needs fonttools, brotli)
import os, re
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from shapely.geometry import box
from shapely.ops import unary_union
here = os.path.dirname(os.path.abspath(__file__)); t = open(here + '/../../shape/tools/haruka_apps_6x6.bdf').read(); U = 100; glyphs = {'.notdef': TTGlyphPen(None).glyph()}; adv = {'.notdef': (600, 0)}; cmap = {}
for m in re.finditer(r'STARTCHAR.*?ENDCHAR', t, re.S):
    g = m[0]; code = int(re.search(r'ENCODING (\d+)', g)[1]); w, h, x, y = map(int, re.search(r'BBX (\S+) (\S+) (\S+) (\S+)', g).groups()); rows = re.search(r'BITMAP\n(.*?)\nENDCHAR', g, re.S)[1].split(); dw = int(re.search(r'DWIDTH (\d+)', g)[1]); pen = TTGlyphPen(None); dots = []
    for j, r in enumerate(rows):
        v = int(r, 16) << 8 >> (4 * len(r))
        if len(r) == 2: v = int(r, 16)
        for i in range(w):
            if v >> (7 - i) & 1: dots.append(box((x + i) * U, (y + h - 1 - j) * U, (x + i + 1) * U, (y + h - j) * U))
    s = unary_union(dots) if dots else None
    for p in (getattr(s, 'geoms', [s]) if s else []):
        for ring in [p.exterior, *p.interiors]:
            c = list(ring.simplify(0).coords)[:-1]; c = c[::-1] if ring.is_ccw == (ring is p.exterior) else c; pen.moveTo(c[0]); [pen.lineTo(q) for q in c[1:]]; pen.closePath()
    n = f'u{code:04X}'; glyphs[n] = pen.glyph(); adv[n] = (dw * U, 0); cmap[code] = n
f = FontBuilder(800, isTTF=True); f.setupGlyphOrder(list(glyphs)); f.setupCharacterMap(cmap); f.setupGlyf(glyphs); f.setupHorizontalMetrics({n: (a, getattr(f.font['glyf'][n], 'xMin', 0) or 0) for n, (a, _) in adv.items()}); f.setupHorizontalHeader(ascent=700, descent=-100)
f.setupNameTable(dict(familyName='haruka_apps 6x6', styleName='Regular', copyright='Copyright (c) 2026 haruka_apps. MIT License')); f.setupOS2(sTypoAscender=700, sTypoDescender=-100, usWinAscent=700, usWinDescent=100); f.setupPost(); f.font.flavor = 'woff2'; f.save(here + '/haruka_apps_6x6.woff2'); print(len(cmap), 'letters,', os.path.getsize(here + '/haruka_apps_6x6.woff2'), 'bytes')
