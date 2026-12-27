#!/usr/bin/env python3
"""The figure as a picture, with Blender (pip install bpy): python3 figure.py VIEW OUT.png WIDTH HEIGHT SAMPLES
VIEWS below: how far it is folded, what is hidden, where the camera stands. The page folds it; its shapes then go to Blender. What you see on the boards are the Gerber files.
PAGE = the page, made with finer pictures: python3 ../make_textures.py ../../../hardware/manufacturing FOLDER 16; node ../build.mjs polygon_web.wasm FOLDER OUT. Needs playwright and Chrome. Copyright (c) 2026 haruka_apps. MIT License."""
import base64, json, math, os, sys, subprocess, numpy as np
view, out, w, h, spp = sys.argv[1], sys.argv[2], *(int(v) for v in sys.argv[3:6]); TMP = os.environ.get('TMPDIR', '/tmp') + '/figure_%d' % os.getpid(); os.makedirs(TMP, exist_ok=True)
# t, face (generation shown by its own links), inside, camera from, to (cm: x right, y back, z up; the floor is z = 0), lens
V = dict(hero=(1, 'calm', 0, (-21, -46, 20), (.2, 0, 7.0), 74), back=(1, 'calm', 0, (17, 46, 21), (0, 0, 7.0), 76), heart=(1, 'happy', 0, (-11.5, -25, 13.0), (-.2, -1, 8.9), 78), half=(.66, 'calm', 0, (-22, -50, 24), (0, 0, 8.0), 66), bones=(1, 'calm', 1, (-19, -46, 19), (.3, 0, 6.9), 74),
    sheet=(0, 'calm', 0, (0, -52, 6.0), (0, 0, 6.0), 50), foot=(1, 'calm', 0, (-20, -17, 6.6), (-1.2, -1.0, 2.3), 92))
t, mood, inside, loc, to, lens = V[view]
TAKE = """() => { const S = polygon.S, L = {}, b64 = a => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); }, seen = {}; S.updateMatrixWorld(true);
  const url = t => { if (!t) return ''; if (seen[t.uuid]) return seen[t.uuid]; if (t.image.toDataURL) return seen[t.uuid] = t.image.toDataURL('image/png'); const c = document.createElement('canvas'), n = c.width = c.height = t.image.width; c.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(t.image.data), n, n), 0, 0); return seen[t.uuid] = 'dot:' + c.toDataURL('image/png'); };
  S.traverseVisible(o => { const m = o.material; if (!o.isMesh || !m || (m.isMeshBasicMaterial && !m.map) || (o.isInstancedMesh && m.metalness === .25)) return; const k = m.uuid, g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry, P = g.attributes.position, N = g.attributes.normal, T = g.attributes.uv, n = P.count, c = o.isInstancedMesh ? o.count : 1;
    const e = L[k] || (L[k] = { basic: !!m.isMeshBasicMaterial, color: m.color.toArray(), rough: m.roughness ?? .5, metal: m.metalness ?? 0, side: m.side, cut: m.alphaTest, map: url(m.map), rm: url(m.roughnessMap), p: [], n: [], t: [] });
    const V = o.position.clone(), M = o.matrixWorld.clone(), I = o.matrixWorld.clone(), p = new Float32Array(n * c * 3), q = new Float32Array(n * c * 3), t = new Float32Array(n * c * 2);
    for (let j = 0; j < c; j++) for (let i = 0; i < n; i++) { const a = j * n + i; M.copy(o.matrixWorld); if (o.isInstancedMesh) { o.getMatrixAt(j, I); M.multiply(I); } else if (o.isSkinnedMesh) M.copy(o.skeleton.bones[g.attributes.skinIndex.getX(i)].matrixWorld); if (o.isInstancedMesh && I.elements[0] === 0) { p.set([0, 9, 0], a * 3); q.set([0, 0, 1], a * 3); continue; }
      V.fromBufferAttribute(P, i).applyMatrix4(M); p.set([V.x, V.y, V.z], a * 3); V.fromBufferAttribute(N, i).transformDirection(M); q.set([V.x, V.y, V.z], a * 3); if (T) t.set([T.getX(i), T.getY(i)], a * 2); }
    e.p.push(b64(p)); e.n.push(b64(q)); e.t.push(b64(t)); }); return Object.values(L); }"""
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']); g = b.new_page(viewport=dict(width=700, height=700)); g.goto('file://' + os.path.abspath(os.environ['PAGE'])); g.wait_for_function('window.polygon', timeout=90000)
    g.evaluate(f"polygon.dark = true; polygon.to({{ t: {t}, yaw: 0, pitch: 0, inside: 0 }})"); g.wait_for_timeout(700); 
    if mood == 'happy': g.evaluate('polygon.press(1)'); g.wait_for_timeout(500)
    for _ in range(60):                                                      # eyes open
        if g.evaluate("(p => { const v = new Float32Array(polygon.X.memory.buffer, polygon.X.tick(0, -1), 16); return v[3] === 0 && v[4] < .05 && Math.abs(v[1]) < .02; })()"): break
        g.wait_for_timeout(50)
    g.evaluate("polygon.snap()"); g.wait_for_timeout(100)
    if inside: g.evaluate("polygon.S.traverse(o => { if (o.isSkinnedMesh || (o.isInstancedMesh && o.material.metalness === 1)) o.visible = false; })")
    L = g.evaluate(TAKE); b.close()
import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; arr = lambda l, k: np.concatenate([np.frombuffer(base64.b64decode(s), np.float32) for s in l]).reshape(-1, k); files = {}
def load(u):
    if u not in files: files[u] = f'{TMP}/{len(files)}.png'; open(files[u], 'wb').write(base64.b64decode(u.split(',')[1]))
    return files[u]
def material(i, e):
    m = bpy.data.materials.new(f'm{i}'); m.use_nodes = True; T = m.node_tree; b = T.nodes['Principled BSDF']; K = T.links.new; I = b.inputs; I['Base Color'].default_value = (*e['color'], 1); I['Roughness'].default_value = e['rough']; I['Metallic'].default_value = e['metal']
    def img(u, cs, near=False): n = T.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(load(u)); n.image.colorspace_settings.name = cs; n.interpolation = 'Closest' if near else 'Linear'; return n
    if e['map'].startswith('dot:'): n = img(e['map'], 'sRGB', True); I['Base Color'].default_value = (0, 0, 0, 1); K(n.outputs[0], I['Emission Color']); I['Emission Strength'].default_value = 1.15; I['Roughness'].default_value = .2; return m
    if e['map']:
        n = img(e['map'], 'sRGB'); K(n.outputs[0], I['Base Color']); (K(n.outputs[1], I['Alpha']) if e['cut'] else None); s = T.nodes.new('ShaderNodeSeparateColor'); K(img(e['rm'], 'Non-Color').outputs[0], s.inputs[0]); u = T.nodes.new('ShaderNodeMath'); u.operation = 'MULTIPLY'; u.inputs[1].default_value = .8; K(s.outputs[2], u.inputs[0]); K(u.outputs[0], I['Metallic'])
        q = T.nodes.new('ShaderNodeMapRange'); q.inputs[3].default_value = .52; q.inputs[4].default_value = .3; K(s.outputs[2], q.inputs[0]); K(q.outputs[0], I['Roughness'])      # the film shines a little, the gold more
        p = T.nodes.new('ShaderNodeBump'); p.inputs['Strength'].default_value = .12; p.inputs['Distance'].default_value = .003; K(n.outputs[0], p.inputs['Height']); K(p.outputs[0], I['Normal'])
    return m
for i, e in enumerate(L):
    P, N, T = arr(e['p'], 3) * 10, arr(e['n'], 3), arr(e['t'], 2); P, N = P[:, [0, 2, 1]] * (1, -1, 1), N[:, [0, 2, 1]] * (1, -1, 1); n = len(P) // 3; me = bpy.data.meshes.new(f'p{i}')      # -> x right, y back, z up, in cm
    if e['side'] == 1: P, N, T = P.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3), -N, T.reshape(-1, 3, 2)[:, ::-1].reshape(-1, 2)
    me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.loops.add(len(P)); me.loops.foreach_set('vertex_index', np.arange(len(P), dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32) * 3); uv = me.uv_layers.new(); uv.data.foreach_set('uv', T.astype(np.float32).ravel()); me.update()
    me.normals_split_custom_set([tuple(v) for v in N]); me.materials.append(material(i, e)); o = bpy.data.objects.new(f'p{i}', me); sc.collection.objects.link(o)
def flat(n, c, r): m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; return m
ROOM = flat('room', (.085, .135, .165), .85)
def room(n, prof):
    k = 72; TAU = 2 * math.pi; me = bpy.data.meshes.new(n); me.from_pydata([(r * math.cos(a * TAU / k), r * math.sin(a * TAU / k), z) for r, z in prof for a in range(k)], [], [(q * k + a, q * k + (a + 1) % k, (q + 1) * k + (a + 1) % k, (q + 1) * k + a) for q in range(len(prof) - 1) for a in range(k)]); [setattr(f, 'use_smooth', True) for f in me.polygons]
    me.materials.append(ROOM); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); return o
low = min(arr(e['p'], 3)[:, 1].min() for e in L) * 10; Z = -.36 if t == 1 else low - (.02 if view != 'sheet' else 60); o = room('table', [(0, Z), (70, Z)]); o = room('wall', [(70, Z)] + [(70 + 40 * math.sin(a * math.pi / 32), 40 + Z - 40 * math.cos(a * math.pi / 32)) for a in range(1, 17)] + [(110, 200)]); o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
if view == 'sheet':                                                           # the flat sheet leans on a wall
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, max(arr(e['p'], 3)[:, 2].min() for e in L) * -10 + 1.2, 0), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(ROOM)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; g = wd.node_tree.nodes['Background']; g.inputs[0].default_value = (.62, .66, .68, 1); g.inputs[1].default_value = .95; side = -1 if view != 'back' else 1
for a, tt, size, power, col in (((-24, side * 22, 34), (0, 0, 6), 14, 3300, (1, .955, .89)), ((30, side * 20, 20), (0, 0, 6), 16, 1100, (.86, .93, 1)), ((6, side * -30, 30), (0, 0, 8), 12, 2100, (1, .97, .93))):
    l = bpy.data.lights.new('a', 'AREA'); l.size, l.energy, l.color = size, power, col; q = bpy.data.objects.new('a', l); sc.collection.objects.link(q); q.location = a; q.rotation_euler = (Vector(tt) - q.location).to_track_quat('-Z', 'Y').to_euler()
c = bpy.data.cameras.new('c'); c.lens = lens; c.clip_end = 1000; o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - o.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o
if view in ('heart', 'foot'): c.dof.use_dof = True; c.dof.focus_distance = (Vector((-.8, -2.6, 9.8) if view == 'heart' else (-2.5, -3, 2.2)) - o.location).length; c.dof.aperture_fstop = 2.2
r = sc.render; r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 16; sc.cycles.sample_clamp_indirect = 6; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.exposure = float(os.environ.get('EXPOSURE', .55)); r.image_settings.file_format = 'PNG'; r.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True); subprocess.run(['rm', '-rf', TMP]); print(out)
