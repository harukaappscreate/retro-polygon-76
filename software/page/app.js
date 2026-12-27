// RETRO POLYGON 76 in a browser. Face, tune, game and moods are the program in WASM (../web); this file shows the body.
// Copyright (c) 2026 haruka_apps. MIT License.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import J from './model.json';
import { Body, ap, mul, smooth, partOf } from './body.js';
import WASM from 'bin:wasm';
import SKINF from 'bin:skin_f'; import SKINB from 'bin:skin_b'; import BONESF from 'bin:bones_f'; import BONESB from 'bin:bones_b'; import TONGF from 'bin:tongue_f'; import TONGB from 'bin:tongue_b';

const $ = q => document.querySelector(q), all = q => [...document.querySelectorAll(q)], bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const X = (await WebAssembly.instantiate(bytes(WASM), {})).instance.exports, body = new Body(J), EDGES = J.tabs.length;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, small = Math.min(screen.width, innerWidth) < 700, GRID = [8, 16, 32, 64];
X.begin(Math.random() * 4e9 >>> 0);

// ---------------------------------------------------------------- words
const EN = { fold: 'Fold it up', flat: 'Lay it flat', game: 'Copy me', stop: 'Stop the game', tip: 'Tip it over', up: 'Help it up', on: 'Sound: on', off: 'Sound: off',
  h0: 'A flat board. Nothing is closed yet', h1: 'Every edge that closes makes face and sound finer', h2: 'Touch something golden. Drag to turn it', h3: 'It fell over. Help it up', hud: (n, l, g) => `${n} of ${EDGES} edges closed, face ${g} x ${g}`,
  g0: 'It looks at a part of its body. Touch the same ones, in the same order', g2: n => n === 1 ? 'Your turn: one' : `Your turn: ${n} in a row`, g3: n => `${n} right!`, ge: n => `Almost. You got ${n}`, nap: 'It fell asleep. Touch it', gen: (c, v) => `${c} colours, ${v === 1 ? 'one voice' : v + ' voices'}` };
const JA = { fold: '折って立たせる', flat: '平らにもどす', game: 'まねっこ', stop: 'まねっこをやめる', tip: 'たおす', up: 'おこす', on: '音：入', off: '音：切', inside: '中を見る',
  h0: '平らな基板。まだ何も閉じていません', h1: 'ふちが閉じるたびに、\u200b顔と音が細かくなります', h2: '金色の所にさわってみてください。\u200bドラッグで回せます', h3: 'たおれてしまいました。\u200bおこしてあげてください', hud: (n, l, g) => `閉じたふち ${n}/${EDGES}、顔 ${g} × ${g}`,
  g0: '人形が見た所を、\u200b同じ順番でさわってください', g2: n => `あなたの番です。${n}つ`, g3: n => `${n}つ、できました！`, ge: n => `おしい。${n}つまでできました`, nap: '眠ってしまいました。さわると起きます', gen: (c, v) => `${c}色、${v}つの声`,
  head: '平らな\u200b基板を\u200b折ると、\u200bヒーローが\u200b立ち上がる。', h2a: '1つの顔の、\u200b4つの世代', p1: '人形は、自分がどこまで出来たかを知っています。平らなうちは、8 × 8ドットの顔と、1つの声の曲。ふちをはんだで閉じるたびに、次の世代へ近づきます。',
  h2b: 'ふちが、そのまま回路', p2: '1本の線が、板のまわりをぐるりと走っています。79本のふちのうち72本で、線はわざと切ってあり、はんだだけがつなぎます。基板はこの線を15の区間に分けて読みます。だから、どこまで閉じたかが分かります。折れていく間に「中を見る」を押すと、線が金色に変わっていくのが見えます。',
  h2c: '76枚の面、\u200b1枚の板、\u200b枠なし', l1: '皮は1枚の曲がる基板です。191 × 360mm。75本の折り目と157個のはんだで、閉じた体になります。高さは耳の先まで156mm。', l2: '黒い線は基板の印刷、白は基板の膜。冠、手ぶくろ、ブーツ、ハートは金めっきです。さわってみてください。',
  l3: '中には骨が立っています。ESP32-S3と画面とスピーカーが載った、硬い基板です。足は、市松模様の床を通ります。', l4: '折る順番は計算で決めました。骨を入れたままでも、面どうしがぶつかりません。',
  h2d: 'まだ作っていません', p3: 'この基板は、まだ誰も作っていません。ここに見えるのは、工場に出すデータから計算した絵です。顔と曲とゲームは、基板に入れるプログラムと同じ物ですが、本物の上で動かしたことはありません。',
  link: '全部のファイルはGitHubにあります。基板、形、プログラム、紙で折れる型紙', foot: 'キー：矢印の上・左・右・下＝頭・両手・ハート、ZとX＝足。haruka_appsの趣味の作品（Retro Board Jam 2026）。非公式で、保証はありません。', figure: '基板を折って作った人形。ドラッグで回り、金色の所にさわれます。', foldlabel: 'どこまで折ったか' };
all('[data-t]').forEach(e => EN[e.dataset.t] = e.textContent); EN.figure = $('#gl').getAttribute('aria-label'); EN.foldlabel = $('#bar').getAttribute('aria-label');
let ja = false; const T = k => (ja ? JA : EN)[k], keep = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } };

// ---------------------------------------------------------------- pictures of the boards: red = copper under the film, green = print, blue = open gold
async function picture(b64, film, print, copper) {
  const im = await createImageBitmap(new Blob([bytes(b64)], { type: 'image/webp' }), { premultiplyAlpha: 'none' }), k = small ? .7 : 1, w = Math.round(im.width * k), h = Math.round(im.height * k), mk = (a, b) => { const c = document.createElement('canvas'); c.width = a; c.height = b; return c; };
  const c = mk(w, h), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, w, h); const d = g.getImageData(0, 0, w, h), p = d.data, m = mk(w >> 1, h >> 1), mg = m.getContext('2d'), md = mg.createImageData(w >> 1, h >> 1), q = md.data, black = film[0] < 128;
  for (let y = 0; y < h >> 1; y++) for (let x = 0; x < w >> 1; x++) { const i = (y * 2 * w + x * 2) * 4, o = (y * (w >> 1) + x) * 4, a = p[i + 2] / 255; q[o] = 255; q[o + 1] = 255 * ((black ? .5 : .64) - (black ? 0 : .1) * a); q[o + 2] = 255 * a; q[o + 3] = 255; }
  for (let i = 0; i < p.length; i += 4) { const a = p[i + 2] / 255, s = p[i + 1] / 255, u = p[i] / 255; for (let j = 0; j < 3; j++) { let v = film[j] + (copper[j] - film[j]) * u; v += ([226, 178, 84][j] - v) * a; v += (print[j] - v) * s; p[i + j] = v; } p[i + 3] = p[i + 3] > 127 ? 255 : 0; }
  g.putImageData(d, 0, 0); mg.putImageData(md, 0, 0); const t = (e, srgb) => { const t = new THREE.CanvasTexture(e); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }, r = t(m); return { map: t(c, true), roughnessMap: r, metalnessMap: r, metalness: 1, roughness: 1 };
}
const WHITE = [[238, 236, 231], [26, 27, 32], [228, 222, 208]], BLACK = [[27, 29, 33], [236, 232, 222], [37, 40, 45]];
const [skinF, skinB, boneF, boneB, tongF, tongB] = await Promise.all([picture(SKINF, ...WHITE), picture(SKINB, ...WHITE), picture(BONESF, ...BLACK), picture(BONESB, ...BLACK), picture(TONGF, ...WHITE), picture(TONGB, ...WHITE)]);

// ---------------------------------------------------------------- the room
const canvas = $('#gl'), R = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'low-power' }); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.toneMapping = THREE.NeutralToneMapping; R.autoClear = false;
const S = new THREE.Scene(); { const p = new THREE.PMREMGenerator(R); S.environment = p.fromScene(new RoomEnvironment(), .04).texture; S.environmentIntensity = .68; }
const cam = new THREE.PerspectiveCamera(2 * Math.atan(1 / 3.4) * 180 / Math.PI, 1, .5, 60), M = new THREE.Group(); M.rotation.x = -Math.PI / 2; M.scale.setScalar(.01); S.add(M); M.updateMatrixWorld();      // inside M: millimetres, x right, y to the back, z up
const sun = new THREE.DirectionalLight('#fff7ea', 1.55); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -.0006; sun.shadow.normalBias = .004; S.add(sun, sun.target); const fill = new THREE.DirectionalLight('#cfe2ee', .4); fill.position.set(3, 1.2, 2.4); S.add(fill);
const v3 = (x, y, z) => new THREE.Vector3(x, y, z), m4 = m => new THREE.Matrix4().set(...m, 0, 0, 0, 1), std = o => new THREE.MeshStandardMaterial(o), plain = (c, r, m = 0) => std({ color: c, roughness: r, metalness: m });

// ---------------------------------------------------------------- the skin: 76 plates and 79 tabs, each with a motion of its own, in one drawing
const NP = J.faces.length, bones = Array.from({ length: NP + EDGES }, () => { const b = new THREE.Bone(); b.matrixAutoUpdate = false; M.add(b); return b; }), part = J.faces.map(f => partOf(f.n));
function skinGeo(back) {
  const pos = [], nor = [], uv = [], idx = [], wei = [], z = back ? -.08 : .08;
  const plate = (s, b) => { const p = []; for (let i = 0; i < s.length; i += 2) p.push(new THREE.Vector2(s[i], s[i + 1])); for (const t of THREE.ShapeUtils.triangulateShape(p, [])) { const q = t.map(i => p[i]), ccw = (q[1].x - q[0].x) * (q[2].y - q[0].y) - (q[1].y - q[0].y) * (q[2].x - q[0].x) > 0; for (const e of ccw !== back ? q : [q[0], q[2], q[1]]) { pos.push(e.x, e.y, z); nor.push(0, 0, back ? -1 : 1); uv.push(e.x / J.sheet[0], e.y / J.sheet[1]); idx.push(b, 0, 0, 0); wei.push(1, 0, 0, 0); } } };
  J.faces.forEach((f, i) => plate(f.s, i)); J.tabs.forEach((t, i) => plate(t.s, NP + i));
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(idx, 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(wei, 4)); g.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(pos.length).fill(1), 3)); return g;
}
// few dots need a sharper picture
const sharp = { value: 0 }, crisp = m => { m.onBeforeCompile = s => { s.uniforms.sharp = sharp; s.fragmentShader = 'uniform float sharp;\n' + s.fragmentShader.replace('#include <map_fragment>', 'vec4 sampledDiffuseColor = texture2D(map, vMapUv, sharp); diffuseColor *= sampledDiffuseColor;'); }; return m; };
const skeleton = new THREE.Skeleton(bones, bones.map(() => new THREE.Matrix4())), skins = [[false, skinF], [true, skinB]].map(([b, t]) => { const m = new THREE.SkinnedMesh(skinGeo(b), crisp(std({ ...t, alphaTest: .5, vertexColors: true }))); m.bind(skeleton, new THREE.Matrix4()); m.matrixAutoUpdate = false; m.frustumCulled = false; m.castShadow = m.receiveShadow = true; S.add(m); return m; });
// thin bars: the outlines of the plates and the line along the edges, both only for looking inside
const bar = new THREE.BoxGeometry(1, 1, 1), segs = []; J.faces.forEach((f, i) => { for (let j = 0; j < f.s.length; j += 2) { const k = (j + 2) % f.s.length; segs.push([i, f.s[j], f.s[j + 1], f.s[k], f.s[k + 1]]); } });
const wires = []; for (const [i, k, ...p] of J.line) for (let j = 0; j + 3 < p.length; j += 2) wires.push([i, p[j], p[j + 1], p[j + 2], p[j + 3], k]);
const bars = (list, w, h, z, mat) => { const I = new THREE.InstancedMesh(bar, mat, list.length); I.frustumCulled = false; I.userData = list.map(([i, a, b, c, d]) => { const l = Math.hypot(c - a, d - b) || 1e-3, x = (c - a) / l, y = (d - b) / l, L = l + w; return { i, m: [x * L, -y * w, 0, (a + c) / 2, y * L, x * w, 0, (b + d) / 2, 0, 0, h, z] }; }); M.add(I); return I; };
const outline = bars(segs, .28, .28, 0, new THREE.MeshBasicMaterial({ color: '#dfe9ec', transparent: true, opacity: .55 })), wire = bars(wires, .95, .3, -.3, std({ color: '#ffffff', roughness: .35, metalness: .25 })), open = new THREE.Color('#5d7480'), gold = new THREE.Color('#ffc24a'); wires.forEach((_, i) => wire.setColorAt(i, open));
// solder: a dome on each rivet, when its edge is closed
const dots = J.tabs.flatMap((t, i) => t.r.map(p => [i, t.g, ...p])), dome = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2).rotateX(Math.PI / 2), plain('#d5d8da', .22, 1), dots.length); dome.frustumCulled = false; dome.castShadow = true; M.add(dome);
// the tongue
const tongue = (() => { const N = 112, g = new THREE.BufferGeometry(), idx = []; for (let i = 0; i + 1 < N; i++) idx.push(2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 2, 2 * i + 1, 2 * i + 3); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 6), 3)); const uv = []; for (let i = 0; i < N; i++) for (const x of [0, 1]) uv.push(x, i / 110); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); const P = new THREE.Group(); P.matrixAutoUpdate = false; M.add(P); for (const [t, s] of [[tongF, THREE.FrontSide], [tongB, THREE.BackSide]]) { const m = new THREE.Mesh(g, std({ ...t, side: s })); m.frustumCulled = false; m.receiveShadow = true; P.add(m); } return { P, g, N }; })();

// ---------------------------------------------------------------- the rigid boards. Skeleton and ears: x right, z up; the floor: x right, y to the back
const hold = new THREE.Group(), edge = plain('#8f7a48', .8); hold.matrixAutoUpdate = false; M.add(hold); const v2 = f => { const r = []; for (let i = 0; i < f.length; i += 2) r.push(new THREE.Vector2(f[i], f[i + 1])); return r; };
function board(b, to) {
  const e = v2(b.e), h = b.h.map(v2); if (THREE.ShapeUtils.isClockWise(e)) e.reverse(); h.forEach(x => { if (!THREE.ShapeUtils.isClockWise(x)) x.reverse(); }); const pts = e.concat(...h), f = THREE.ShapeUtils.triangulateShape(e, h), G = new THREE.Group(), t = J.T / 2; to.add(G);
  const face = (z, rev, mat) => { const a = [], u = []; for (const q of f) for (const i of rev ? [q[0], q[2], q[1]] : q) { a.push(pts[i].x, pts[i].y, z); u.push((b.o[0] + pts[i].x) / J.panel[0], 1 - (b.o[1] - pts[i].y) / J.panel[1]); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(a, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.computeVertexNormals(); const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; G.add(m); };
  face(t, false, boneMatF); face(-t, true, boneMatB); const a = []; for (const c of [e, ...h]) c.forEach((p, i) => { const q = c[(i + 1) % c.length]; a.push(p.x, p.y, -t, q.x, q.y, -t, q.x, q.y, t, p.x, p.y, -t, q.x, q.y, t, p.x, p.y, t); }); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(a, 3)); g.computeVertexNormals(); G.add(new THREE.Mesh(g, edge)); return G;
}
const boneMatF = std(boneF), boneMatB = std(boneB), stand = (g, y) => { g.rotation.x = Math.PI / 2; g.position.y = y; return g; }, bone = stand(board(J.bone, hold), J.bone.y), ears = J.ears.map(e => stand(board(e, hold), J.ear_y)), floor = board(J.floor, M), late = [bone, ...ears];
const plastic = plain('#17181b', .5), chip = plain('#24262a', .55), steel = plain('#c4c6c6', .3, 1), tan = plain('#a58b66', .6), res = plain('#1f2226', .5), COL = { S3: steel, FPC: plastic, USB: steel, TACT: plastic, C: tan, R: res, RN: res, F: plain('#2f4a3a', .6) };
const box = (to, m, x, y, z, w, d, h) => { const o = new THREE.Mesh(bar, m); o.position.set(x, y, z + h / 2); o.scale.set(w, d, h); o.castShadow = o.receiveShadow = true; to.add(o); return o; };
for (const [k, x, y, w, d, h] of J.parts.bone) box(bone, COL[k] || chip, x, y, J.T / 2, w, d, h); for (const [k, x, y, w, d, h] of J.parts.floor) box(floor, COL[k] || chip, x, y, J.T / 2, w, d, h);
{ const c = new THREE.CylinderGeometry(1, 1, 1, 40).rotateX(Math.PI / 2), s = J.speaker; for (const [m, r, h, z] of [[plastic, s.d / 2, 5.2, 0], [plain('#3a3d42', .7), s.d / 2 - 2.5, .4, 5.0]]) { const o = new THREE.Mesh(c, m); o.position.set(s.x, s.z, -J.T / 2 - z - h / 2); o.scale.set(r, r, h); bone.add(o); } }
// the display, and its cable
const D = J.display, zc = J.anchor3[0][2] + (J.anchor3[2][2] - J.anchor3[0][2]) / 2, lcd = GRID.map(n => { const t = new THREE.DataTexture(new Uint8Array(n * n * 4), n, n); t.colorSpace = THREE.SRGBColorSpace; t.flipY = true; t.magFilter = t.minFilter = THREE.NearestFilter; return t; }), glass = new THREE.MeshBasicMaterial({ map: lcd[0] });
{ const o = new THREE.Mesh(bar, plastic); o.position.set((D.x0 + D.x1) / 2, (D.y0 + D.y1) / 2, (D.z0 + D.z1) / 2); o.scale.set(D.x1 - D.x0, D.y1 - D.y0, D.z1 - D.z0); hold.add(o); const g = new THREE.Mesh(new THREE.PlaneGeometry(27.72, 27.72), glass); g.rotation.x = Math.PI / 2; g.position.set(0, D.y0 - .06, zc); hold.add(g);
  const foam = new THREE.Mesh(new THREE.ExtrudeGeometry((() => { const s = new THREE.Shape(v2([-17.6, -17.6, 17.6, -17.6, 17.6, 17.6, -17.6, 17.6])); s.holes.push(new THREE.Path(v2([-14.4, -14.4, -14.4, 14.4, 14.4, 14.4, 14.4, -14.4]))); return s; })(), { depth: 3.6, bevelEnabled: false }), plain('#0e0f12', .95)); foam.rotation.x = Math.PI / 2; foam.position.set(0, -25 + 3.9, zc); hold.add(foam);
  const c = new THREE.CubicBezierCurve(new THREE.Vector2(D.y0 + .5, D.z0), new THREE.Vector2(D.y0 + .5, D.z0 - 3.4), new THREE.Vector2(D.y0 + 2, D.z0 - 2.4), new THREE.Vector2(J.bone.y - 3.2, 91.3)).getPoints(24), a = [], ix = []; c.forEach((p, i) => { a.push(-9.85, p.x, p.y, 9.85, p.x, p.y); if (i) ix.push(2 * i - 2, 2 * i - 1, 2 * i, 2 * i, 2 * i - 1, 2 * i + 1); }); const g2 = new THREE.BufferGeometry(); g2.setAttribute('position', new THREE.Float32BufferAttribute(a, 3)); g2.setIndex(ix); g2.computeVertexNormals(); hold.add(new THREE.Mesh(g2, std({ color: '#b9752a', roughness: .45, metalness: .1, side: THREE.DoubleSide }))); }

// ---------------------------------------------------------------- the picture grows with the generations: few big dots and few colours first
const LINES = [124, 200, 340, 0], SKY = [3, 6, 20, 0], quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
const A = [44, 66, 78], Z = [150, 172, 176], bands = n => Array.from({ length: n + 1 }, (_, i) => A.map((a, k) => a + (Z[k] - a) * i / n)), OWN = [[20, 21, 26], [250, 246, 238], [212, 200, 176], [255, 218, 138], [222, 164, 76], [140, 94, 42], [18, 22, 38], [255, 232, 184], [150, 140, 122]];
const PAL = [[...bands(3), ...OWN], [...bands(6), ...OWN, [238, 128, 130], [92, 104, 150], [84, 58, 30], [62, 64, 72], [232, 226, 212], [186, 132, 58], [184, 190, 192]]].map(p => { const o = p.map(c => new THREE.Vector3(...c.map(v => v / 255))); while (o.length < 24) o.push(o[0]); return o; });
const flat = (frag, uniforms) => { const m = new THREE.Mesh(tri, new THREE.ShaderMaterial({ uniforms, vertexShader: 'varying vec2 u; void main(){ u = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: frag, depthTest: false, depthWrite: false })); m.frustumCulled = false; const s = new THREE.Scene(); s.add(m); return { s, u: uniforms }; };
const BAYER = 'float bayer(vec2 p){ ivec2 q = ivec2(p) & 3; int v[16] = int[16](0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5); return (float(v[q.y * 4 + q.x]) + .5) / 16.; }';
const sky = flat(`varying vec2 u; void main(){ gl_FragColor = vec4(pow(mix(vec3(44., 66., 78.), vec3(150., 172., 176.), 1. - u.y) / 255., vec3(2.2)), 1.);
  #include <colorspace_fragment>
}`, {});
// the first two generations have a palette, the third has 12 steps for each colour. Dots of two colours next to each other mix in the eye
const old = flat(`varying vec2 u; uniform sampler2D t; uniform float n; uniform float bands; uniform vec3 pal[24]; uniform vec2 size; ${BAYER}
void main(){ vec4 a = texture2D(t, u); float v = (1. - u.y) * bands; v = min(1., (floor(v) + step(.4 + .55 * bayer(u * size), fract(v))) / bands); vec3 back = mix(vec3(44., 66., 78.), vec3(150., 172., 176.), v) / 255.; gl_FragColor = vec4(a.a > 0. ? a.rgb / a.a : a.rgb, 1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  vec3 c = mix(back, gl_FragColor.rgb, a.a); float d = bayer(u * size) - .5;
  if (n > 0.) c = floor(c * (n - 1.) + .5 + d * .7) / (n - 1.); else { c += d * .07; float far = 9.; vec3 b = c; for (int i = 0; i < 24; i++) { vec3 e = pal[i] - c; float q = dot(e, e); if (q < far) { far = q; b = pal[i]; } } c = b; }
  gl_FragColor = vec4(a.a > 0. ? c : back, 1.); }`, { t: { value: null }, n: { value: 0 }, bands: { value: 3 }, pal: { value: PAL[0] }, size: { value: new THREE.Vector2(1, 1) } });
let target = null, block = 1;
function paint() {
  const g = now.gen, W = canvas.width, H = canvas.height; sharp.value = g < 3 ? -1.4 : -.4;
  if (g < 3) { block = Math.max(1, Math.round(H / LINES[g] / (st.inside > 0 ? 1.7 : 1))); const w = Math.ceil(W / block), h = Math.ceil(H / block); if (!target || target.width !== w || target.height !== h) { target?.dispose(); target = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); } R.setRenderTarget(target); } else R.setRenderTarget(null);
  R.setClearColor(0, 0); R.clear(); if (g === 3) { R.render(sky.s, quadCam); R.clearDepth(); } R.render(S, cam); if (g < 3) { R.setRenderTarget(null); old.u.t.value = target.texture; old.u.bands.value = SKY[g]; old.u.n.value = g < 2 ? 0 : 12; old.u.pal.value = PAL[Math.min(g, 1)]; old.u.size.value.set(target.width, target.height); R.render(old.s, quadCam); }
}

// ---------------------------------------------------------------- the moment that is shown
const st = { t: calm ? 1 : 0, dirn: 0, yaw: calm ? -.42 : 0, pitch: calm ? .21 : .06, want: null, inside: 0, tip: 0, tipTo: 0, tipV: 0 }, now = { gen: 0 }; let pose = null, closed = -1, links = -1, lit = null, dirty = true, posed = '';
const wide = [1, .3, 1], tmp = new THREE.Matrix4();
function place() {
  const key = st.t + '/' + (st.inside > 0); if (key === posed) return; posed = key; pose = body.pose(st.t); const s = smooth(.93, 1, st.t);
  pose.plates.forEach((m, i) => { bones[i].matrix.copy(m4(m)); }); pose.tabs.forEach((m, i) => bones[NP + i].matrix.copy(m4(m))); skeleton.bones.forEach(b => { b.matrixWorldNeedsUpdate = true; });
  dots.forEach(([i, g, x, y], k) => { const on = body.shut(i, st.t) && st.t > 0 ? 1 : 0; dome.setMatrixAt(k, tmp.copy(m4(mul(pose.plates[g], [1.0 * on, 0, 0, x, 0, 1.0 * on, 0, y, 0, 0, .55 * on, .08])))); }); dome.instanceMatrix.needsUpdate = true;
  if (st.inside > 0) { for (const I of [outline, wire]) { I.userData.forEach((e, k) => I.setMatrixAt(k, tmp.copy(m4(mul(pose.plates[e.i], e.m))))); I.instanceMatrix.needsUpdate = true; } wires.forEach((e, k) => wire.setColorAt(k, body.link(e[5], st.t) ? gold : open)); wire.instanceColor.needsUpdate = true; }
  // the skeleton comes from behind, held to the plate of the face; the ears are pushed in when all the rest is closed
  const away = 190 * (1 - smooth(0, .16, st.t)); hold.matrix.copy(tmp.makeTranslation(0, away, 0)); hold.visible = st.t > 0; const h = 46 * (1 - smooth(.955, .992, st.t)); ears.forEach((e, k) => { const g = k ? 1 : -1; e.position.set(.394 * h * g, J.ear_y, .919 * h); e.visible = st.t > .955; }); floor.visible = s > 0; floor.position.set(0, 0, -90 * (1 - s) - .3 - J.T / 2);
  // the tongue goes in first
  const P = body.tongue(smooth(.01, .14, st.t)), a = tongue.g.attributes.position, w = J.tongue.cut[2] / 2, [rx, ry] = J.tongue.root; for (let i = 0; i < tongue.N; i++) { const [x, y] = P[Math.min(i, P.length - 1)]; a.setXYZ(2 * i, rx - w, ry + x, -y); a.setXYZ(2 * i + 1, rx + w, ry + x, -y); } a.needsUpdate = true; tongue.g.computeVertexNormals(); tongue.P.matrix.copy(m4(pose.plates[J.anchor])); tongue.P.matrixWorldNeedsUpdate = true;
}
function shine() { const k = now.lit; if (k === lit) return; lit = k; const c = skins[0].geometry.attributes.color, i = skins[0].geometry.attributes.skinIndex; for (let v = 0; v < c.count; v++) { const b = i.getX(v), on = k >= 0 && b < NP && (part[b] === k || k === 0 && part[b] === 6); c.setXYZ(v, on ? 1.5 : 1, on ? 1.42 : 1, on ? 1.2 : 1); } c.needsUpdate = true; ears.forEach(() => 0); dirty = true; }
function look() {
  const asp = canvas.width / canvas.height, k = Math.min(1, st.tip / 1.6), f = body.frame(st.t, asp, st.pitch, k), d = f.half * 3.4, cy = Math.cos(st.yaw), sy = Math.sin(st.yaw), cp = Math.cos(st.pitch), sp = Math.sin(st.pitch); lower = innerWidth < 600 ? .05 : .03;
  const q = f.target, c = [q[0] - sy * cp * d, q[1] - cy * cp * d, q[2] + sp * d]; cam.position.set(c[0] * .01, c[2] * .01, -c[1] * .01); cam.up.set(0, 1, 0); cam.lookAt(q[0] * .01, q[2] * .01, -q[1] * .01); cam.near = Math.max(.1, d * .01 - 5); cam.far = d * .01 + 6; cam.aspect = asp; cam.setViewOffset(asp * 1000, 1000, 0, -1000 * lower, asp * 1000, 1000); cam.updateProjectionMatrix();
  const r = f.half * .013; sun.target.position.set(q[0] * .01, q[2] * .01, -q[1] * .01); sun.position.copy(sun.target.position).add(v3(-2.6, 3.8, 4.2).multiplyScalar(Math.max(1, r * .5))); Object.assign(sun.shadow.camera, { left: -r * 1.4, right: r * 1.4, top: r * 1.4, bottom: -r * 1.4, near: .5, far: 14 * Math.max(1, r * .5) }); sun.shadow.camera.updateProjectionMatrix();
  // lying down: figure and floor turn about the edge of the floor
  const a = st.tip, C = Math.cos(a), s = Math.sin(a); M.matrixAutoUpdate = false; const x0 = 60, z0 = -1.9, T = m4([C, 0, s, x0 - C * x0 - s * z0, 0, 1, 0, 0, -s, 0, C, z0 + s * x0 - C * z0]); M.matrix.copy(new THREE.Matrix4().makeRotationX(-Math.PI / 2).scale(v3(.01, .01, .01))).multiply(T); M.matrixWorldNeedsUpdate = true;
}
let lower = .03;
function skinLook() { const x = st.inside, m = skins.map(s => s.material); skins.forEach((s, i) => { const on = x > 0; if (m[i].transparent !== on) { m[i].transparent = on; m[i].depthWrite = !on; m[i].alphaTest = on ? 0.02 : .5; m[i].needsUpdate = true; s.castShadow = !on; s.renderOrder = on ? 5 : 0; } m[i].opacity = 1 - .84 * x; }); skins[1].visible = !(x > 0); outline.visible = wire.visible = x > 0; outline.material.opacity = .5 * x; dome.visible = x < .5; tongue.P.visible = true; }

// ---------------------------------------------------------------- sound
let ac = null, out = null, gains = [], sound = true, t0 = 0, made = [], fx = []; const RATE = X.rate(), EIGHTH = X.length() / RATE / 64, NAMES = 10;
function prepare() { if (made.length < 4) { const p = X.voice(made.length); made.push(new Float32Array(X.memory.buffer, p, X.length()).slice()); return true; } if (fx.length < NAMES) { const n = X.blip(fx.length); fx.push(new Float32Array(X.memory.buffer, X.samples(), n).slice()); return true; } return false; }
(function later() { const f = () => { if (prepare()) later(); }; window.requestIdleCallback ? requestIdleCallback(f, { timeout: 1500 }) : setTimeout(f, 120); })();
function audio() {
  if (!sound) return; if (ac) { if (ac.state !== 'running') ac.resume(); return; } const A = window.AudioContext || window.webkitAudioContext; if (!A) return; ac = new A(); while (prepare()); out = ac.createGain(); out.gain.value = .55; out.connect(ac.destination); const mk = f => { const b = ac.createBuffer(1, f.length, RATE); b.copyToChannel(f, 0); return b; };
  fx = fx.map(mk); t0 = ac.currentTime + .08; made.forEach(f => { const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = mk(f); s.loop = true; g.gain.value = 0; s.connect(g); g.connect(out); s.start(t0); gains.push(g); }); made = [0, 0, 0, 0]; mixed = '';
}
let mixed = ''; function mix(v) { if (!ac) return; const k = v.map(x => x.toFixed(2)).join(); if (k !== mixed) { mixed = k; v.forEach((x, i) => gains[i].gain.setTargetAtTime(x, ac.currentTime, .06)); } }
function blip(k, v = 1) { if (!ac || !sound || !fx[k]) return; const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = fx[k]; g.gain.value = v; s.connect(g); g.connect(out); s.start(); }
document.addEventListener('visibilitychange', () => { if (ac && sound) document.hidden ? ac.suspend() : ac.resume(); });

// ---------------------------------------------------------------- words and buttons
let msg = '', until = 0, over = 0; const say = (s, d = 3) => { msg = s; until = performance.now() + d * 1000; label(); };
function label() {
  $('#fold').textContent = T(st.dirn > 0 || !st.dirn && st.t > .5 ? 'flat' : 'fold'); const playing = now.game > 0; $('#game').textContent = T(playing ? 'stop' : 'game'); $('#tip').textContent = T(st.tipTo ? 'up' : 'tip'); $('#snd').textContent = T(sound ? 'on' : 'off'); $('#inside').setAttribute('aria-pressed', inside > 0); for (const b of ['#game', '#tip']) $(b).disabled = st.t < 1;
  $('#hud').textContent = T('hud')(closed, links, GRID[now.gen]); [...$('#dots').children].forEach((e, i) => e.classList.toggle('on', body.link(i, st.t))); $('#say').textContent = msg || (now.game === 2 ? T('g2')(now.len) : now.light < .3 && st.t === 1 && over ? T('nap') : T(st.tipTo ? 'h3' : st.t >= 1 ? 'h2' : st.t > 0 ? 'h1' : 'h0')); gens.forEach((g, i) => g.fig.classList.toggle('now', i === now.gen));
}
function words() { document.documentElement.lang = ja ? 'ja' : 'en'; all('[data-t]').forEach(e => e.textContent = T(e.dataset.t)); canvas.setAttribute('aria-label', T('figure')); $('#bar').setAttribute('aria-label', T('foldlabel')); $('#lang').textContent = ja ? 'English' : '日本語'; $('#lang').lang = ja ? 'en' : 'ja'; gens.forEach((g, i) => { g.cap.innerHTML = `<b>${GRID[i]} x ${GRID[i]}</b>`; g.cap.append(T('gen')([2, 4, 16, 256][i], i + 1)); }); msg = ''; label(); }
const gens = GRID.map(n => { const fig = document.createElement('figure'), c = document.createElement('canvas'), cap = document.createElement('figcaption'); c.width = c.height = n; fig.append(c, cap); $('#gens').append(fig); return { fig, cap, x: c.getContext('2d'), im: new ImageData(n, n) }; }); for (let i = 0; i < 15; i++) $('#dots').append(document.createElement('i'));
let inside = 0; const up = () => { st.tipTo = 0; X.lie(0); };
$('#fold').onclick = () => { audio(); if (st.tipTo) up(); X.play(0); X.stay(); st.dirn = st.dirn > 0 || !st.dirn && st.t > .5 ? -1 : 1; wait = 0; msg = ''; label(); };
$('#bar').oninput = e => { audio(); X.stay(); st.t = +e.target.value / 1000; st.dirn = 0; wait = 1e9; if (st.tipTo) { up(); st.tip = 0; } X.play(0); msg = ''; dirty = true; label(); };
$('#inside').onclick = () => { audio(); X.stay(); inside = inside ? 0 : 1; label(); };
$('#game').onclick = () => { audio(); X.stay(); if (now.game > 0) { X.play(0); msg = ''; } else { if (st.tipTo) up(); inside = 0; X.play(1); st.want = -.35; say(T('g0'), 5); } step.soon = true; label(); };
$('#tip').onclick = () => { audio(); X.stay(); if (st.tipTo) up(); else { st.tipTo = 1.6; st.tipV = 0; X.lie(1); } msg = ''; label(); };
$('#snd').onclick = () => { sound = !sound; keep('polygon.sound', sound ? 'on' : 'off'); if (sound) { audio(); if (out) out.gain.setTargetAtTime(.55, ac.currentTime, .02); } else if (out) out.gain.setTargetAtTime(0, ac.currentTime, .02); label(); };
$('#lang').onclick = () => { ja = !ja; keep('polygon.lang', ja ? 'ja' : 'en'); words(); };
if (keep('polygon.lang') === 'ja') ja = true; if (keep('polygon.sound') === 'off') sound = false;

// ---------------------------------------------------------------- fingers
const at3 = v3(0, 0, 0); let drag = null;
function touch(e) {                      // the nearest golden part under the finger
  const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, scr = p => { at3.set(...p).applyMatrix4(M.matrixWorld).project(cam); return [(at3.x + 1) / 2 * r.width, (1 - at3.y) / 2 * r.height, at3.z]; }; let best = null; M.updateMatrixWorld(true);
  const test = (pts, k) => { const Q = pts.map(scr); let on = false; for (let i = 0, j = Q.length - 1; i < Q.length; j = i++) if ((Q[i][1] > y) !== (Q[j][1] > y) && x < (Q[j][0] - Q[i][0]) * (y - Q[i][1]) / (Q[j][1] - Q[i][1]) + Q[i][0]) on = !on; if (!on) return; const z = Q.reduce((a, q) => a + q[2], 0) / Q.length; if (!best || z < best.z) best = { z, k }; };
  J.faces.forEach((f, i) => { const p = []; for (let k = 0; k < f.s.length; k += 2) p.push(ap(pose.plates[i], [f.s[k], f.s[k + 1], 0])); test(p, part[i]); }); J.ears.forEach(b => { const p = []; for (let i = 0; i < b.e.length; i += 2) if (b.e[i + 1] > 133) p.push([b.e[i], J.ear_y, b.e[i + 1]]); test(p, 6); }); return best && best.k;
}
function press(k) { audio(); X.stay(); over = 1; if (st.t < 1 || st.tipTo || k == null || k < 0) return; X.press(k); step.soon = true; }
canvas.onpointerdown = e => { audio(); X.stay(); drag = { x: e.clientX, y: e.clientY, yaw: st.yaw, pitch: st.pitch, far: 0 }; st.want = null; canvas.style.cursor = 'grabbing'; try { canvas.setPointerCapture(e.pointerId); } catch (e) { } };
canvas.onpointermove = e => { if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far = Math.max(drag.far, Math.hypot(dx, dy)); if (drag.far > 6) { st.yaw = drag.yaw + dx * .011; if (e.pointerType === 'mouse') st.pitch = Math.max(-.25, Math.min(1.1, drag.pitch + dy * .008)); dirty = true; } };
canvas.onpointerup = e => { if (drag && drag.far <= 6) press(touch(e)); drag = null; canvas.style.cursor = ''; }; canvas.onpointercancel = () => { drag = null; canvas.style.cursor = ''; };
addEventListener('keydown', e => { if (e.metaKey || e.ctrlKey || e.altKey || /INPUT/.test(e.target.tagName)) return; const k = { ArrowUp: 0, ArrowDown: 1, ArrowLeft: 2, ArrowRight: 3, z: 4, x: 5 }[e.key]; if (k !== undefined && st.t === 1 && (e.target === canvas || now.game > 0)) { press(k); e.preventDefault(); } });

// ---------------------------------------------------------------- every moment
let last = performance.now(), wait = 1.4, faceKey = '', shown = '', slow = 0, ratio = Math.min(devicePixelRatio || 1, 2);
function size() { const w = canvas.clientWidth, h = canvas.clientHeight; R.setPixelRatio(ratio); R.setSize(w, h, false); dirty = true; } new ResizeObserver(size).observe(canvas); size();
function step(ms) {
  const d = Math.min(.05, (ms - last) / 1000); last = ms; const was = st.t;
  if (wait > 0 && wait < 1e8 && !document.hidden) { wait -= d; if (wait <= 0 && !st.dirn && st.t === 0) { st.dirn = 1; label(); } }
  if (st.dirn && wait <= 0) { st.t = Math.max(0, Math.min(1, st.t + st.dirn * d / (st.t < .55 ? 8 : 13))); if (st.t === 0 || st.t === 1) { st.dirn = 0; if (st.t === 1) X.cheer(); label(); }
    if (!drag) { const w = -.42 * smooth(.02, .2, st.t) + .3 * Math.sin(st.t * Math.PI) * smooth(.15, .5, st.t), p = .06 + .15 * smooth(.05, .4, st.t), k = Math.min(1, d * 2.5); st.yaw += (w - st.yaw) * k; st.pitch += (p - st.pitch) * k; } }
  if (st.want !== null && !drag) { st.yaw += (st.want - st.yaw) * Math.min(1, d * 4); if (Math.abs(st.yaw - st.want) < .004) st.want = null; dirty = true; }
  const n = body.closed(st.t); if (n !== closed) { if (n > closed && st.dirn > 0 && closed >= 0) blip(7, .35); closed = n; links = body.linksClosed(st.t); X.links(links); step.soon = true; }
  // it falls, bounces a little on its hand, and stays; and up again
  if (st.tipTo > st.tip) { st.tipV += 7 * d; st.tip += st.tipV * d; if (st.tip >= st.tipTo) { st.tip = st.tipTo; if (st.tipV > .5) { st.tipV *= -.28; st.tip -= 1e-3; } else st.tipV = 0; } dirty = true; } else if (st.tipTo < st.tip) { st.tip = Math.max(0, st.tip - d * 3.2); dirty = true; }
  X.dizzy(st.tip > .35 && st.tipTo > 0);
  const beat = ac && sound && ac.state === 'running' ? (ac.currentTime - (ac.outputLatency || 0) - t0) / EIGHTH % 64 : -1, v = new Float32Array(X.memory.buffer, X.tick(d, beat), 16), g = now.game, len = now.len; Object.assign(now, { gen: v[0], light: v[6], lit: v[7], game: v[8], len: v[9], score: v[10] }); mix([v[11], v[12], v[13], v[14]]); for (let k; (k = X.sound()) >= 0;) blip(k);
  if (now.game !== g) { if (now.game === 3) say(T('g3')(now.score), 1.2); else if (now.game === 0 && g === 2 && now.score === len - 1 && over) say(T('ge')(now.score), 3.5); else if (now.game === 2) msg = ''; step.soon = true; } if (msg && performance.now() > until) { msg = ''; step.soon = true; } if (now.light < .3 !== step.nap) { step.nap = now.light < .3; step.soon = true; }
  if (st.inside !== inside) { st.inside += Math.sign(inside - st.inside) * Math.min(Math.abs(inside - st.inside), d * 4); dirty = true; }
  const fk = [now.gen, v[1].toFixed(2), v[2].toFixed(2), v[3].toFixed(2), v[4].toFixed(2), v[5], now.light.toFixed(2)].join(); if (fk !== faceKey) { faceKey = fk; const k = X.grid(), i = GRID.indexOf(k), p = X.face(); lcd[i].image.data.set(new Uint8Array(X.memory.buffer, p, k * k * 4)); lcd[i].needsUpdate = true; glass.map = lcd[i]; glass.color.setScalar(.12 + .88 * now.light); dirty = true;
    if (step.gens !== false) gens.forEach((e, i) => { const n = GRID[i]; e.im.data.set(new Uint8Array(X.memory.buffer, X.face_of(i), n * n * 4)); e.x.putImageData(e.im, 0, 0); }); }
  shine(); if (step.soon) { step.soon = false; label(); } if (st.t !== was) { $('#bar').value = Math.round(st.t * 1000); dirty = true; }
  if (dirty && step.see !== false && !api.dark) { dirty = false; const a = performance.now(); place(); skinLook(); look(); paint(); const c = Math.min(80, performance.now() - a); slow = slow * .92 + c * .08; if (slow > 34 && ratio > .8) { ratio *= .8; slow = 16; size(); } }      // one long picture, when it gets ready, does not count
  requestAnimationFrame(step);
}
new IntersectionObserver(e => { step.see = e.at(-1).isIntersecting; dirty = true; }).observe($('#stage')); new IntersectionObserver(e => { step.gens = e.at(-1).isIntersecting; faceKey = ''; }).observe($('#gens'));
const api = window.polygon = { st, now, body, X, press, touch, dark: false, snap() { posed = ''; dirty = false; place(); skinLook(); look(); paint(); }, to(o) { Object.assign(st, o); if ('inside' in o) inside = o.inside; wait = 1e9; dirty = true; posed = ''; }, S, turn(y) { st.want = y; }, look: p => { M.updateMatrixWorld(true); const r = canvas.getBoundingClientRect(); at3.set(...p).applyMatrix4(M.matrixWorld).project(cam); return [r.left + (at3.x + 1) / 2 * r.width, r.top + (1 - at3.y) / 2 * r.height]; }, get closed() { return closed; }, get links() { return links; }, get ac() { return ac; } };
words(); requestAnimationFrame(step);
