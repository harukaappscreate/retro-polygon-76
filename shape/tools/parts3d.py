"""The things inside the body as boxes (mm, body frame: front is -y). Heights from the makers' pages, see SPEC.md."""
import numpy as np, bone, bonetex
FRONT = bone.Y0 - bone.T / 2; BACK = bone.Y0 + bone.T / 2
HEIGHT = dict(SKIN=3.9, ESP32=3.1, LCD=3.9, EXP=1.2, ACC=.95, AMP=.8, LDO=1.45, BLK=1.1)
FOAM = 3.95      # between the face and the display: so its cable reaches the skeleton
FACE_Y = -25.; FACE_Z = (89.0, 125.0)
def boxes():
    """name -> (x0, x1, y0, y1, z0, z1)"""
    o = {}
    for n, x, z, w, h, c in bonetex.PARTS: o[n] = (x - w / 2, x + w / 2, FRONT - HEIGHT[n], FRONT, z - h / 2, z + h / 2)
    a = 14 / 2 ** .5
    o['SPEAKER a'] = (-14, 14, BACK, BACK + 5.2, 53.5 - 5.8, 53.5 + 5.8); o['SPEAKER b'] = (-5.8, 5.8, BACK, BACK + 5.2, 39.5, 67.5); o['SPEAKER c'] = (-a, a, BACK, BACK + 5.2, 53.5 - a, 53.5 + a)
    return o
def display():
    import body; M = body.build(); P = M.v[M.f[M.name.index('face_front')]]; cz = (P[:, 2].min() + P[:, 2].max()) / 2; y = P[:, 1].max()
    f = y + .15 + FOAM; return (-16.26, 16.26, f, f + 2.25, cz - 19.26, cz + 16.06), P      # drawing of the display: the 240 x 240 dots begin 2.20 below its upper edge, cable down
def tris(b):
    x0, x1, y0, y1, z0, z1 = b; v = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    q = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
    return [v[[a, b_, c]] for a, b_, c, d in q] + [v[[a, c, d]] for a, b_, c, d in q]
if __name__ == '__main__':
    d, P = display(); print('face_front', P.round(2).tolist()); print('display', d)
