//! The tune in four voices, one for each generation, and the little sounds of
//! the body. Original music for this figure. 32000 samples a second, made while
//! it plays: nothing is stored but the notes.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use crate::Part;

pub const RATE: u32 = 32_000;
/// The tune is 64 eighths long, at 126 quarters a minute.
pub const STEPS: u32 = 64;
/// Samples until it begins again.
pub const LOOP: u32 = place(STEPS * 4);
/// Notes begin on a grid of quarters of an eighth. This is the sample where grid line `q` is.
const fn place(q: u32) -> u32 {
    (q * 40_000 * 2 + 21) / 42
}
/// `len` hundredths of an eighth in samples.
const fn long(len: u32) -> u32 {
    ((len as u64 * 160_000 * 2 + 2100) / 4200) as u32
}

const HOLD: u8 = 1;
#[rustfmt::skip]
/// The melody as MIDI numbers, one for each eighth. 1 holds the last one, 0 is a rest.
pub const LEAD: [u8; 64] = [
    74, 1, 78, 81,  1, 78, 81, 86,   85, 1, 81, 76,  1, 81, 85,  1,   83, 1, 78, 74,  1, 78, 83, 86,   83, 81, 79, 1, 74,  1, 79,  1,
    81, 1, 78, 74,  0, 74, 78, 81,   76, 1, 81, 85,  1, 83, 81,  1,   79, 1, 83, 86,  1, 83, 79, 83,   81, 79, 78, 76, 1, 73, 76, 1,
];
const CHORDS: [[u8; 3]; 8] = [[62, 66, 69], [61, 64, 69], [59, 62, 66], [59, 62, 67], [62, 66, 69], [61, 64, 69], [59, 62, 67], [61, 64, 69]];
const BASS: [u8; 8] = [50, 45, 47, 43, 50, 45, 43, 45];

/// Turns per sample of a MIDI note, 2^32 = one turn.
const fn turn(midi: u8) -> u32 {
    let (mut f, mut k) = (440.0f64 / RATE as f64 * 4294967296.0, 69);
    while k < midi {
        f *= 1.0594630943592953;
        k += 1;
    }
    while k > midi {
        f /= 1.0594630943592953;
        k -= 1;
    }
    f as u32
}
static TURN: [u32; 128] = {
    let mut t = [0; 128];
    let mut i = 0;
    while i < 128 {
        t[i] = turn(i as u8);
        i += 1;
    }
    t
};

/// sin(2 pi p), p from 0 to 1, right to about 0.0000001.
fn sin1(p: f32) -> f32 {
    let mut x = p - libm::floorf(p);
    x = if x < 0.25 { x } else if x < 0.75 { 0.5 - x } else { x - 1. };
    let z = x * x;
    x * (6.283_185 + z * (-41.341_665 + z * (81.601_63 + z * (-76.564_67 + z * 39.652_8))))
}
fn unit(p: u32) -> f32 {
    (p >> 8) as f32 * (1. / 16_777_216.)
}

#[derive(Clone, Copy, PartialEq)]
enum Wave {
    Pulse(u32),
    /// A triangle in steps
    Tri,
    Bell,
    Kick,
    Snare,
    Hat,
}
#[derive(Clone, Copy)]
struct Note {
    voice: u8,
    wave: Wave,
    turn: u32,
    p: u32,
    i: u32,
    /// Samples held, and samples to fade after that.
    hold: u32,
    fade: u32,
    volume: f32,
    e: f32,
    down: f32,
    f: f32,
}
const NONE: Note = Note { voice: 9, wave: Wave::Tri, turn: 0, p: 0, i: 0, hold: 0, fade: 0, volume: 0., e: 0., down: 0., f: 0. };

pub struct Tune {
    at: u32,
    line: u32,
    notes: [Note; 24],
    noise: u16,
    keep: f32,
    /// How loud each voice is and where it goes to.
    level: [f32; 4],
    want: [f32; 4],
}
impl Tune {
    pub const fn new() -> Self {
        Tune { at: 0, line: 0, notes: [NONE; 24], noise: 0x5A17, keep: 0., level: [0.; 4], want: [0.; 4] }
    }
    /// Loudness of the four voices. They get there in some hundredths of a second.
    pub fn voices(&mut self, want: [f32; 4]) {
        self.want = want;
    }
    /// The same at once, for tests and for the page.
    pub fn only(&mut self, k: usize) {
        self.want = [0.; 4];
        self.want[k] = 1.;
        self.level = self.want;
    }
    /// The sample that comes next.
    pub fn at(&self) -> u32 {
        self.at
    }
    fn add(&mut self, voice: u8, wave: Wave, turn: u32, hold: u32, fade: u32, volume: f32) {
        // exp(-2.2 t) for the notes, exp(-j / k) for the drums
        let down = match wave {
            Wave::Kick => 0.998_889_5,
            Wave::Snare => 0.998_750_8,
            Wave::Hat => 0.994_134_9,
            _ => 0.999_931_25,
        };
        if let Some(n) = self.notes.iter_mut().find(|n| n.voice > 3) {
            *n = Note { voice, wave, turn, p: 0, i: 0, hold, fade, volume, e: 1., down, f: if wave == Wave::Kick { 1. } else { 0. } };
        }
    }
    /// All that begins on grid line `q`.
    fn begin(&mut self, q: u32) {
        const DAY: u32 = 1 << 30; // a quarter of a turn
        let fade = |ms: u32| ms * RATE / 1000;
        let lead = |i: usize| (LEAD[i] > HOLD).then(|| (TURN[LEAD[i] as usize], 1 + LEAD[i + 1..].iter().take_while(|n| **n == HOLD).count() as u32));
        let bar = (q / 32) as usize;
        let chord = CHORDS[bar];
        if q % 4 == 0 {
            let (i, in_bar) = ((q / 4) as usize, q / 4 % 8);
            if let Some((t, n)) = lead(i) {
                self.add(0, Wave::Pulse(2 * DAY), t, long(n * 88), fade(20), 0.16);
            }
            if let Some(j) = [0, 3, 4, 6].iter().position(|b| *b == in_bar) {
                let t = TURN[BASS[bar] as usize];
                self.add(2, Wave::Tri, if j == 3 { t / 2 * 3 } else { t }, long([260, 80, 160, 160][j]), fade(30), 0.26);
            }
            if matches!(in_bar, 0 | 4 | 5) {
                self.add(3, Wave::Kick, 0, 2600, 0, 0.34);
            }
            if matches!(in_bar, 2 | 6) {
                self.add(3, Wave::Snare, 0, 3200, 0, 0.13);
            }
        }
        // the echo comes an eighth and a half later, an octave lower
        let e = (q + STEPS * 4 - 6) % (STEPS * 4);
        if e % 4 == 0 {
            if let Some((t, n)) = lead((e / 4) as usize) {
                self.add(1, Wave::Pulse(DAY), t / 2, long(n * 60), fade(50), 0.06);
            }
        }
        if q % 2 == 0 {
            let i = q % 32 / 2;
            let t = TURN[chord[[0, 1, 2, 1][i as usize % 4]] as usize];
            self.add(1, Wave::Pulse(DAY), if i % 8 > 3 { t * 2 } else { t }, long(42), fade(20), 0.055);
        }
        if q % 4 == 2 {
            self.add(3, Wave::Hat, 0, 700, 0, 0.05);
        }
        if q % 32 < 3 {
            self.add(3, Wave::Bell, TURN[chord[(q % 32) as usize] as usize] * 2, long(600), fade(300), 0.035);
        }
    }
    fn noise(&mut self) -> f32 {
        self.noise = self.noise >> 1 ^ if self.noise & 1 == 1 { 0xB400 } else { 0 };
        (self.noise & 255) as f32 / 127.5 - 1.
    }
    pub fn play(&mut self, out: &mut [f32]) {
        for o in out {
            while self.line < STEPS * 4 && self.at == place(self.line) {
                self.begin(self.line);
                self.line += 1;
            }
            let mut sum = [0.; 4];
            for k in 0..self.notes.len() {
                if self.notes[k].voice > 3 {
                    continue;
                }
                if matches!(self.notes[k].wave, Wave::Hat) || matches!(self.notes[k].wave, Wave::Snare) && self.notes[k].i % 3 == 0 {
                    self.keep = self.noise();
                }
                let n = &mut self.notes[k];
                n.p = n.p.wrapping_add(n.turn);
                let i = n.i;
                let v = match n.wave {
                    Wave::Pulse(d) => if n.p < d { 1. } else { -1. },
                    Wave::Tri => {
                        let p = unit(n.p);
                        libm::floorf(if p < 0.5 { 4. * p - 1. } else { 3. - 4. * p } * 7.5 + 0.5) * (1. / 7.5)
                    }
                    Wave::Bell => {
                        let p = unit(n.p);
                        sin1(p + 1.4 / core::f32::consts::TAU * sin1(p * 2.))
                    }
                    Wave::Kick => {
                        // it falls from 180 to 50 vibrations a second
                        n.p = n.p.wrapping_add(((50. + 130. * n.f) * (4_294_967_296. / RATE as f32)) as u32);
                        n.f *= 0.997_621_9;
                        sin1(unit(n.p))
                    }
                    Wave::Snare | Wave::Hat => self.keep,
                };
                let drum = matches!(n.wave, Wave::Kick | Wave::Snare | Wave::Hat);
                let mut e = n.e * n.volume;
                if !drum {
                    if i < 60 {
                        e *= i as f32 * (1. / 60.);
                    }
                    if i > n.hold {
                        e *= 1. - (i - n.hold) as f32 / n.fade as f32;
                    }
                }
                sum[n.voice as usize] += v * e;
                n.e *= n.down;
                n.i += 1;
                if n.i >= n.hold + n.fade {
                    n.voice = 9;
                }
            }
            *o = 0.;
            for k in 0..4 {
                self.level[k] += (self.want[k] - self.level[k]) * (1. / (0.06 * RATE as f32));
                *o += sum[k] * self.level[k];
            }
            self.at += 1;
            if self.at == LOOP {
                (self.at, self.line, self.noise) = (0, 0, 0x5A17);
            }
        }
    }
}
impl Default for Tune {
    fn default() -> Self {
        Self::new()
    }
}

/// The little sounds.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Sound {
    Part(Part),
    /// An edge has closed.
    Seal,
    Down,
    Up,
}
/// One of them while it plays.
#[derive(Clone, Copy)]
pub struct Blip {
    what: Sound,
    i: u32,
    p: u32,
    e: f32,
    f: f32,
}
impl Blip {
    pub fn new(what: Sound) -> Self {
        Blip { what, i: 0, p: 0, e: 1., f: 1. }
    }
    fn notes(self) -> (&'static [u8], u32, u32) {
        use Part::*;
        let n: &[u8] = match self.what {
            Sound::Part(Crown) => &[86, 90, 93],
            Sound::Part(Ear) => &[93, 86],
            Sound::Part(Heart) => &[78, 81],
            Sound::Part(GloveL) => &[69],
            Sound::Part(GloveR) => &[74],
            Sound::Part(BootL) => &[62],
            Sound::Part(BootR) => &[66],
            _ => &[86],
        };
        let boot = matches!(self.what, Sound::Part(BootL | BootR));
        (n, if self.what == Sound::Part(Heart) { RATE * 13 / 100 } else { RATE * 7 / 100 }, if boot { 1 << 31 } else { 1 << 30 })
    }
    pub fn len(&self) -> u32 {
        match self.what {
            Sound::Down | Sound::Up => RATE / 2,
            _ => {
                let (n, step, _) = self.notes();
                n.len() as u32 * step + RATE * 28 / 100
            }
        }
    }
    pub fn is_empty(&self) -> bool {
        self.i >= self.len()
    }
}
impl Iterator for Blip {
    type Item = f32;
    fn next(&mut self) -> Option<f32> {
        let (len, i) = (self.len(), self.i);
        if i >= len {
            return None;
        }
        self.i += 1;
        if let Sound::Down | Sound::Up = self.what {
            // a slide, 0.45 s long
            let (from, step) = if self.what == Sound::Up { (220., 1.000_096_27) } else { (880., 0.999_889_8) };
            self.p = self.p.wrapping_add((from * self.f * (4_294_967_296. / RATE as f32)) as u32);
            if i < RATE * 45 / 100 {
                self.f *= step;
            }
            return Some(if self.p < 1 << 31 { 0.09 } else { -0.09 } * (1. - i as f32 / len as f32));
        }
        let (notes, step, duty) = self.notes();
        let k = (i / step).min(notes.len() as u32 - 1);
        let j = i - k * step;
        if j == 0 {
            (self.p, self.e) = (0, 1.);
        }
        self.p = self.p.wrapping_add(TURN[notes[k as usize] as usize]);
        let v = if self.p < duty { 0.17 } else { -0.17 } * self.e * (j as f32 / 40.).min(1.) * ((len - 1 - i) as f32 / 300.).min(1.);
        self.e *= 0.999_718_8; // exp(-9 t)
        Some(v)
    }
}
