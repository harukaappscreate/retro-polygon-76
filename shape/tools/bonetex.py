"""Picture of the skeleton board, front side. 1 black mask, 2 white print, 3 gold, 4 light grey (metal), 5 dark grey (plastic), 6 black part, 7 blue-grey"""
import numpy as np, math, sys
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
import bone, art
from shapely import affinity
PX = 8
# parts: name, centre x, centre z, width, height, colour
PARTS = [('SKIN', 0, 128.7, 19.7, 4.6, 5), ('ESP32', 0, 106.5, 25.5, 18.0, 4), ('LCD', 0, 91.2, 19.7, 4.6, 5), ('EXP', -18.8, 109.0, 6.4, 7.8, 6), ('ACC', 0, 82.0, 2, 2, 6), ('AMP', -9.5, 71.0, 3, 3, 6), ('LDO', 9.5, 71.0, 2.9, 2.8, 6), ('BLK', 18.0, 97.0, 2.9, 2.4, 6)]
def bones(b):
    def limb(x, z, u, v, r=1.5, k=2.3):
        l = LineString([(x, z), (u, v)]); g = l.buffer(r, cap_style=2); L = math.hypot(u - x, v - z); dx, dz = (u - x) / L, (v - z) / L
        return unary_union([g] + [Point(px_ + s * -dz * k * .7, pz + s * dx * k * .7).buffer(k * .85) for px_, pz in ((x, z), (u, v)) for s in (1, -1)])
    o = []
    for s in (1, -1): o += [limb(s * 18, 64.5, s * 34, 64.5), limb(s * 39, 64.5, s * 50, 64.5, 1.3, 1.9), limb(s * 11.0, 38, s * 11.4, 24), limb(s * 11.6, 18, s * 12, 7)]
    for z in (74.2, 60, 56, 52, 48, 44): o.append(box(-3.4, z - 1.2, 3.4, z + 1.2).buffer(.3))
    for z, w in ((58.4, 11.5), (54.4, 10.8), (50.4, 9.6)):
        for s in (1, -1): o.append(LineString([(s * 4.6, z), (s * w * .85, z - .4), (s * w, z - 2.0)]).buffer(.55))
    return unary_union(o).intersection(b.buffer(-.8))
def both(p): return unary_union([p, affinity.scale(p, -1, 1, origin=(0, 0))])
def ears():
    """gold of the ears; at the foot it reaches the edge, there it is soldered to the crown"""
    o = bone.ear()[1]; foot = o.intersection(LineString(bone.SKIN).buffer(2.0, cap_style=2)); return both(unary_union([o.buffer(-.8), foot]).buffer(.01))
def draw(px=PX):
    b = bone.bone(); eo = both(bone.ear()[0]); x0, z0, x1, z1 = unary_union([b, eo]).bounds; W, H = int((x1 - x0) * px) + 1, int((z1 - z0) * px) + 1
    im = Image.new('P', (W, H), 0); d = ImageDraw.Draw(im)
    q = lambda c: [((x - x0) * px, (z1 - z) * px) for x, z in c]
    def fill(g, v):
        for p in art.polys(g):
            if p.interiors:
                m = Image.new('L', (W, H), 0); e = ImageDraw.Draw(m); e.polygon(q(p.exterior.coords), fill=255)
                for r in p.interiors: e.polygon(q(r.coords), fill=0)
                im.paste(v, mask=m)
            else: d.polygon(q(p.exterior.coords), fill=v)
    fill(b, 1)
    fill(bones(b), 2); fill(both(bone.ear()[1]), 1); fill(ears(), 3)
    for s in (1, -1):
        for dx in (-1.9, 1.9): fill(box(s * 12 + dx - 1.0, -2.6, s * 12 + dx + 1.0, -.2), 3)
    for n, x, z, w, h, c in PARTS:
        fill(box(x - w / 2 - .5, z - h / 2 - .5, x + w / 2 + .5, z + h / 2 + .5), 1); fill(box(x - w / 2, z - h / 2, x + w / 2, z + h / 2), c)
        if n == 'ESP32': fill(box(x - w / 2, z - h / 2, x - w / 2 + 6.5, z + h / 2), 6); fill(box(x - 4.5, z - 7.2, x + 11.5, z + 7.2).difference(box(x - 4, z - 6.7, x + 11, z + 6.7)), 7)
    return np.array(im), (x0, z0, x1, z1)
if __name__ == '__main__':
    a, b = draw(); im = Image.fromarray(a.astype(np.uint8), 'P'); im.putpalette([90, 110, 120, 30, 34, 40, 226, 224, 214, 214, 160, 74, 160, 166, 174, 66, 70, 78, 12, 12, 14, 110, 120, 130]); im.save('../bonetex.png')
