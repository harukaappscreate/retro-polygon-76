# The pictures on the 3D figure are the files for the factory. usage: python3 make_textures.py ../../hardware/manufacturing OUT_FOLDER [dots per mm]    (needs gerbv, opencv, numpy, ezdxf)
# skin:  red = copper under the film, green = black print, blue = open gold, alpha 0 = a hole
# bones: red = copper under the black film, green = white print, blue = open gold, alpha 0 = a hole
import subprocess, sys, os, glob, re, json, cv2, numpy as np
I, O = sys.argv[1:3]; K = float(sys.argv[3]) if len(sys.argv) > 3 else 8; os.makedirs(O, exist_ok=True); here = os.path.dirname(os.path.abspath(__file__)); M = json.load(open(here + '/model.json'))
def side(name, W, H, s, k, holes, ss=3):
    d = I + '/' + name.split('-')[-1] + '/gerber/'
    def lay(n):
        subprocess.run(['gerbv', '-x', 'png', '-D', f'{25.4*k*ss:.3f}', '-O', '0.0000x0.0000', '-W', f'{W/25.4:.5f}x{H/25.4:.5f}', '-B', '0', '-b#000000', '-f#FFFFFF', '-o', O + '/_l.png', glob.glob(f'{d}*{s}_{n}.g*')[0]], capture_output=True)
        i = cv2.imread(O + '/_l.png', 0); return cv2.convertScaleAbs(i, alpha=255.0 / max(1, i.max()))
    cu, mk, sk = lay('Cu'), lay('Mask'), lay('Silkscreen'); gold = cv2.min(cu, mk); sk = cv2.min(sk, 255 - mk); under = cv2.min(cu, 255 - mk); h, w = cu.shape
    solid = np.full((h, w), 255, np.uint8); q = lambda x, y: (int(round(x * w / W * 16)), int(round(y * h / H * 16)))
    for f in glob.glob(d + '*.drl'):
        t = open(f).read(); tools = {m[1]: float(m[2]) for m in re.finditer(r'^T(\d+)C([\d.]+)', t, re.M)}; now = None
        for line in t.split('\n'):
            if m := re.match(r'^T(\d+)$', line): now = tools.get(m[1])
            m = re.match(r'^X(-?[\d.]+)Y(-?[\d.]+)(?:G85X(-?[\d.]+)Y(-?[\d.]+))?', line)
            if m and now and now > .45:
                a = q(float(m[1]), H + abs(float(m[2])) * 0 - float(m[2])); b = q(float(m[3]), H - float(m[4])) if m[3] else a; cv2.line(solid, a, b, 0, max(1, int(round(now * w / W))), cv2.LINE_AA, 4) if a != b else cv2.circle(solid, a, int(now / 2 * w / W * 16), 0, -1, cv2.LINE_AA, 4)
    for r in holes: cv2.fillPoly(solid, [np.array([q(x, y) for x, y in zip(r[::2], r[1::2])], np.int32)], 0, cv2.LINE_AA, 4)
    size = (int(round(W * k)), int(round(H * k))); r = lambda i, n=17: (cv2.resize(i, size, interpolation=cv2.INTER_AREA) // n) * n; return cv2.merge([r(gold), r(sk), r(under), r(solid, 85)])
def save(n, im): p = f'{O}/{n}.webp'; cv2.imwrite(p, im, [cv2.IMWRITE_WEBP_QUALITY, 101]); print(p, im.shape, os.path.getsize(p) // 1024, 'KB'); return im
W, H = M['sheet']
for s, k in (('F', K), ('B', K * .75)):
    save('skin_' + s.lower(), side('retro-polygon-76-skin', W, H, s, k, M['openings']))
    x, y, w, h = M['tongue']['cut']; im = side('retro-polygon-76-skin', W, H, s, 10, []); save('tongue_' + s.lower(), im[int(y * 10):int((y + h) * 10), int(x * 10):int((x + w) * 10)])
W, H = M['panel']
for s in 'FB': save('bones_' + s.lower(), side('retro-polygon-76-bones', W, H, s, K, []))
