//! The face on the little display. One drawing in four generations: the more
//! edges are closed, the finer the grid and the more colours.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

/// Dots in a row, colours and voices of the four generations.
pub const GRID: [usize; 4] = [8, 16, 32, 64];
pub const COLOURS: [u16; 4] = [2, 4, 16, 256];
pub const MOST: usize = 64;

pub type Rgb = [u8; 3];
type C = [f32; 3];

#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub enum Mood {
    #[default]
    Calm,
    Happy,
    Dizzy,
    Wow,
}

/// What the face does. `gx`, `gy`: where it looks, -1 to 1. `blink`, `mouth`: 0 to 1.
#[derive(Clone, Copy, PartialEq, Debug, Default)]
pub struct Face {
    pub gx: f32,
    pub gy: f32,
    pub blink: f32,
    pub mouth: f32,
    pub mood: Mood,
}

const NIGHT: C = [18., 22., 38.];
const CREAM: C = [255., 232., 184.];
const ROSE: C = [238., 128., 130.];
const WHITE: C = [250., 250., 250.];
const PAL4: [C; 4] = [NIGHT, CREAM, ROSE, [92., 104., 150.]];
#[rustfmt::skip]
const PAL16: [C; 16] = [
    NIGHT, [30., 38., 66.], [52., 62., 104.], [92., 104., 150.], [150., 160., 196.], [255., 244., 214.], CREAM, [240., 196., 120.],
    [206., 146., 70.], ROSE, [255., 170., 160.], [168., 72., 96.], [120., 200., 190.], [70., 140., 150.], WHITE, [8., 10., 18.],
];

/// The first generation is drawn by hand: one byte is a row, the highest bit is on the left.
const SPRITES: [[u8; 8]; 5] = [
    [0, 0, 0b0100_0010, 0b0100_0010, 0, 0b0010_0100, 0b0001_1000, 0],
    [0, 0, 0, 0b0100_0010, 0, 0b0010_0100, 0b0001_1000, 0],
    [0, 0b0100_0010, 0b1010_0101, 0, 0, 0b0010_0100, 0b0001_1000, 0],
    [0, 0b1010_0101, 0b0100_0010, 0b1010_0101, 0, 0b0101_0100, 0b0010_1010, 0],
    [0, 0b0100_0010, 0b0100_0010, 0b0100_0010, 0, 0b0001_1000, 0b0001_1000, 0],
];

fn near(palette: &[C], c: C) -> C {
    let far = |p: &C| (p[0] - c[0]) * (p[0] - c[0]) + (p[1] - c[1]) * (p[1] - c[1]) + (p[2] - c[2]) * (p[2] - c[2]);
    let (mut best, mut least) = (palette[0], f32::MAX);
    for p in palette {
        let d = far(p);
        if d < least {
            (best, least) = (*p, d);
        }
    }
    best
}
fn mix(a: C, b: C, t: f32) -> C {
    [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]
}
fn sq(x: f32) -> f32 {
    x * x
}
/// Rounds as JavaScript does: halves go up.
fn round(x: f32) -> i32 {
    libm::floorf(x + 0.5) as i32
}

/// The colour of the drawing at x, y in -1 to 1, y up. `t` is half of the thinnest line that the grid can show.
fn ink(x: f32, y: f32, s: &Face, fine: bool, t: f32) -> C {
    let mut c = if fine { mix([12., 15., 28.], [40., 50., 88.], (0.5 + 0.42 * y - 0.25 * x.abs()).clamp(0., 1.)) } else { NIGHT };
    let (gx, gy, open) = (s.gx * 0.14, s.gy * 0.12, 1. - s.blink);
    for e in [-1., 1.] {
        let (dx, dy) = (x - (e * 0.43 + gx), y - (0.12 + gy));
        match s.mood {
            Mood::Happy => {
                let r = sq(dx) + sq(dy + 0.12);
                if r < sq(0.27) && r > sq(0.13) && dy > -0.12 {
                    c = CREAM; // arches
                }
            }
            Mood::Dizzy => {
                if dx.abs().max(dy.abs()) < 0.24 && (dx - dy).abs().min((dx + dy).abs()) < 0.13 {
                    c = CREAM; // crosses
                }
            }
            _ => {
                let h = (if s.mood == Mood::Wow { 0.36 } else { 0.3 } * open + 0.035).max(t);
                if sq(sq(dx / 0.165)) + sq(sq(dy / h)) < 1. {
                    c = if fine { mix([255., 214., 140.], [255., 244., 214.], (0.5 + dy / h * 0.5).clamp(0., 1.)) } else { CREAM };
                    if fine && open > 0.5 && sq(dx + 0.05) + sq(dy - h * 0.5) < sq(0.05) {
                        c = WHITE;
                    }
                    if fine && open > 0.5 && dy < -h * 0.55 {
                        c = mix(c, [240., 196., 120.], 0.6);
                    }
                }
            }
        }
    }
    for e in [-1., 1.] {
        if (x - e * 0.7 - gx * 0.6).abs() < 0.13 && (y + 0.32 - gy * 0.6).abs() < 0.07 {
            c = if fine { mix(c, ROSE, 0.85) } else { ROSE };
        }
    }
    let (mx, my, m) = (x - gx * 1.1, y + 0.46 - gy, s.mouth);
    if m > 0.08 {
        if sq(mx / 0.17) + sq(my / (0.05 + 0.17 * m)) < 1. {
            c = if my < -0.02 - 0.08 * m { [255., 170., 160.] } else { [168., 72., 96.] };
        }
    } else if s.mood == Mood::Dizzy {
        // a line that goes up and down
        let up = libm::floorf(mx * 24. / core::f32::consts::PI) as i32 & 1 == 0;
        if mx.abs() < 0.26 && (my - if up { 0.06 } else { -0.06 }).abs() < t {
            c = CREAM;
        }
    } else if mx.abs() < 0.22 && (my + 0.04 - sq(mx / 0.22) * 0.12).abs() < t {
        c = CREAM;
    }
    c
}

/// Draws generation `gen` (0 to 3), row by row from the top left. Uses the first n * n of `out`.
pub fn draw(gen: usize, s: &Face, out: &mut [Rgb; MOST * MOST]) {
    let n = GRID[gen];
    out[..n * n].chunks_mut(n).enumerate().for_each(|(j, r)| row(gen, s, j, r));
}
/// One row of it, `j` from the top.
pub fn row(gen: usize, s: &Face, j: usize, out: &mut [Rgb]) {
    let n = GRID[gen];
    if gen == 0 {
        let k = match s.mood {
            Mood::Calm if s.blink > 0.5 => 1,
            _ if s.mouth > 0.3 => 4,
            Mood::Calm => 0,
            Mood::Happy => 2,
            Mood::Dizzy => 3,
            Mood::Wow => 4,
        };
        let (right, y) = (round(s.gx), j as i32 + round(s.gy * 0.8));
        for (i, o) in out[..n].iter_mut().enumerate() {
            let x = i as i32 - right;
            let on = (0..8).contains(&x) && (0..8).contains(&y) && SPRITES[k][y as usize] >> (7 - x) & 1 == 1;
            *o = bytes(if on { CREAM } else { NIGHT });
        }
        return;
    }
    let q = if gen == 1 { 1 } else { 2 }; // looks at so many points across one dot
    let (scale, share, t) = (2. / (n * q) as f32, 1. / (q * q) as f32, (0.068 * 16. / n as f32).max(0.045));
    for (i, o) in out[..n].iter_mut().enumerate() {
        let mut c = [0.; 3];
        for v in 0..q {
            for u in 0..q {
                let at = |a: usize, b: usize| ((a * q + b) as f32 + 0.5) * scale - 1.;
                let p = ink(at(i, u), -at(j, v), s, gen > 1, t);
                (0..3).for_each(|k| c[k] += p[k]);
            }
        }
        c.iter_mut().for_each(|k| *k *= share);
        *o = match gen {
            1 => bytes(near(&PAL4, c)),
            2 => {
                // two dots next to each other mix in the eye
                let d = if (i + j) & 1 == 1 { 9. } else { -9. };
                bytes(near(&PAL16, [c[0] + d, c[1] + d, c[2] + d]))
            }
            _ => bytes(c).map(|k| k & 0xF8),
        };
    }
}
fn bytes(c: C) -> Rgb {
    c.map(|k| k as u8)
}
