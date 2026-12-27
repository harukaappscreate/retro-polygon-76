// The sheet as a mechanism: plates joined by folds, posed for any moment of the folding. Used by the page and by the pictures.
// Copyright (c) 2026 haruka_apps. MIT License.
export const V = { sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], norm: a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); } };
// a rigid motion is 12 numbers, row by row
export const I12 = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];
export const ap = (m, p) => [m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[3], m[4] * p[0] + m[5] * p[1] + m[6] * p[2] + m[7], m[8] * p[0] + m[9] * p[1] + m[10] * p[2] + m[11]];
export const mul = (a, b) => { const o = new Array(12); for (let i = 0; i < 3; i++) for (let j = 0; j < 4; j++) o[i * 4 + j] = a[i * 4] * b[j] + a[i * 4 + 1] * b[4 + j] + a[i * 4 + 2] * b[8 + j] + (j === 3 ? a[i * 4 + 3] : 0); return o; };
export const inv = m => { const o = [m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0]; for (let i = 0; i < 3; i++) o[i * 4 + 3] = -(o[i * 4] * m[3] + o[i * 4 + 1] * m[7] + o[i * 4 + 2] * m[11]); return o; };
export function hinge(h, a) {            // turn by a around the line h = [ax, ay, bx, by] of the sheet
  const dx = h[2] - h[0], dy = h[3] - h[1], l = Math.hypot(dx, dy), x = dx / l, y = dy / l, c = Math.cos(a), s = Math.sin(a), C = 1 - c;
  const R = [c + x * x * C, x * y * C, y * s, 0, y * x * C, c + y * y * C, -x * s, 0, -y * s, x * s, c, 0], p = ap(R, [h[0], h[1], 0]); R[3] = h[0] - p[0]; R[7] = h[1] - p[1]; R[11] = -p[2]; return R;
}
export const ease = t => t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t), smooth = (a, b, x) => ease((x - a) / (b - a));
// which part of the body a plate belongs to, numbered as in ../figure
const PART = { crown: 0, heart: 1, gloveL: 2, gloveR: 3, bootL: 4, bootR: 5, ear: 6 };
export const partOf = n => /^crown_(side|fc|bc)/.test(n) ? PART.ear : /^(crown|top)/.test(n) ? PART.crown : n === 'belly' ? PART.heart : /^(glove|tip)/.test(n) ? PART['glove' + n.slice(-1)] : /^boot_(front|out)/.test(n) ? PART['boot' + n.slice(-1)] : -1;
export class Body {
  constructor(J) {
    this.J = J; const N = J.seq.length, L = 1 / (N * .5 + 1); this.win = J.faces.map(() => [0, 1]);
    J.seq.forEach((g, k) => { const a = k * .5 * L; for (const f of g) this.win[f] = [a, a + 1.5 * L]; });          // the folds in the order that was found without a collision, each a little before the last one ends
    this.seal = J.tabs.map(t => this.doneAt(t.f, t.g));
    // where the plate of the face stands in the end; the sheet hangs on it from the beginning
    const s = J.faces[J.anchor].s, P = []; for (let i = 0; i < s.length; i += 2) P.push([s[i], s[i + 1], 0]);
    const Q = J.anchor3, e1 = V.norm(V.sub(P[1], P[0])), f1 = V.norm(V.sub(Q[1], Q[0])), e2 = [-e1[1], e1[0], 0]; let n = [0, 0, 0]; Q.forEach((q, i) => n = V.add(n, V.cross(q, Q[(i + 1) % Q.length]))); n = V.norm(n);
    const f2 = V.cross(n, f1), R = []; for (let i = 0; i < 3; i++) { for (let j = 0; j < 3; j++) R.push(f1[i] * e1[j] + f2[i] * e2[j] + (j === 2 ? n[i] : 0)); R.push(0); }
    const p = ap(R, P[0]); for (let i = 0; i < 3; i++) R[i * 4 + 3] = Q[0][i] - p[i]; this.home = R; this.path = this.around();
  }
  doneAt(f, g) {                         // an edge is shut when every fold between its two plates has ended
    const F = this.J.faces, up = i => { const o = []; while (F[i].par !== undefined) { o.push(i); i = F[i].par; } return o; }, a = up(f), b = up(g); let t = 0;
    for (const i of a) if (!b.includes(i)) t = Math.max(t, this.win[i][1]); for (const i of b) if (!a.includes(i)) t = Math.max(t, this.win[i][1]); return Math.min(t, 1);
  }
  pose(t) {                              // {plates, tabs}: motions from the sheet to the room (x right, y to the back, z up, mm). The anchor stays where it is
    const J = this.J, F = J.faces, M = new Array(F.length); for (const i of J.order) M[i] = F[i].par === undefined ? I12 : mul(M[F[i].par], hinge(F[i].h, F[i].a * ease((t - this.win[i][0]) / (this.win[i][1] - this.win[i][0]))));
    const W = mul(this.home, inv(M[J.anchor])); for (let i = 0; i < M.length; i++) M[i] = mul(W, M[i]);
    return { plates: M, tabs: J.tabs.map((q, i) => { const w = ease(t / Math.max(.02, this.seal[i] * .72)); return mul(M[q.f], mul(hinge(q.h, q.a * w), [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, -.24 * w])); }) };
  }
  shut(i, t) { return t >= this.seal[i] - 1e-9; }
  closed(t) { return this.seal.reduce((n, _, i) => n + this.shut(i, t), 0); }
  link(k, t) { return this.J.links[k].every(i => this.shut(i, t)); }
  linksClosed(t) { return this.J.links.reduce((n, _, k) => n + this.link(k, t), 0); }
  around() {                             // the box around the sheet at 41 moments, widened and smoothed, so that a camera can follow and nothing leaves the picture
    const o = []; for (let k = 0; k <= 40; k++) { const M = this.pose(k / 40).plates, b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; this.J.faces.forEach((f, i) => { for (let j = 0; j < f.s.length; j += 2) { const p = ap(M[i], [f.s[j], f.s[j + 1], 0]); for (let q = 0; q < 3; q++) { b[q] = Math.min(b[q], p[q]); b[q + 3] = Math.max(b[q + 3], p[q]); } } }); o.push(b); }
    const at = (a, k) => a[Math.max(0, Math.min(40, k))], near = [-4, -3, -2, -1, 0, 1, 2, 3, 4], wide = o.map((_, k) => near.map(d => at(o, k + d)).reduce((a, b) => a.map((v, q) => q < 3 ? Math.min(v, b[q]) : Math.max(v, b[q]))));
    return wide.map((_, k) => { const a = [0, 0, 0, 0, 0, 0]; let w = 0; for (const d of near) { const g = 5 - Math.abs(d); w += g; at(wide, k + d).forEach((v, q) => a[q] += v * g); } return a.map(v => v / w); });
  }
  // what a camera with this picture height / distance has to do: {target, half} in mm. asp = width / height, tip = 0 .. 1 lying down
  frame(t, asp, pitch = 0, tip = 0) {
    const k = Math.min(40, t * 40), i = Math.floor(k), f = k - i, B = this.path[i].map((v, q) => v + (this.path[Math.min(40, i + 1)][q] - v) * f), s = smooth(.93, 1, t);
    const hx = Math.max((B[3] - B[0]) / 2, 40) + 8, hy = (B[4] - B[1]) / 2 * (1 - s), hz = (B[5] - B[2]) / 2 * Math.cos(pitch) + hy * Math.abs(Math.sin(pitch)) + 8;
    const half = Math.max(hz, hx / asp) * 1.1 * (1 - s) + Math.max(101, 78 / asp) * s * (1 + .25 * tip);
    return { target: [(B[0] + B[3]) / 2 * (1 - s) + 132 * Math.sin(tip * 1.6) * tip, -8 * (1 - s), (B[2] + B[5]) / 2 * (1 - s) + 69 * s - 12 * tip], half, stand: s };
  }
  // the tongue: from the upper edge of the window once round behind the plate, up, and into its connector. u = 0 flat .. 1 in its place. Points [along the face downwards, to the back] from the root
  tongue(u) {
    const D = this.J.display, z0 = this.J.anchor3[0][2] + (this.J.anchor3[2][2] - this.J.anchor3[0][2]) / 2 + 14.5, R = 1, up = D.z1 + .3 - z0, to = Math.atan2(128.7 - (D.z1 + .3 + R), (this.J.bone.y - .8 - 1.35) - (-25 + 3 * R)), L = this.J.tongue.cut[3], P = [[0, 0]]; let a = 0, x = 0, y = 0;
    for (let s = 0, d = .25; s < L - 1.6 * u; s += d) { const r1 = Math.PI * R, r2 = r1 + up, k = s < r1 ? 1 / R : s < r2 ? 0 : s < r2 + (Math.PI / 2 - to) * R ? -1 / R : 0; a += k * d * u; x += Math.cos(a) * d; y += Math.sin(a) * d; P.push([x, y]); } return P;
  }
}
