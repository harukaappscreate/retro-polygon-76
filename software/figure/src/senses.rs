//! The senses: the line along the edges, the gold, and which way is up.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use crate::Part;

/// 16 taps sit on one long line that runs through 72 edges: 15 links between
/// them. A link is closed when all of its edges are soldered. The taps are on the
/// 16 inputs of a TCA9555, in the order T0, T15, T14 ... T1 (hardware/tools/design.py).
pub const TAPS: usize = 16;
pub const fn input_of(tap: usize) -> usize {
    (TAPS - tap) % TAPS
}
/// Reads the links one after the other: pulls tap k down and looks if tap k + 1 follows.
#[derive(Default)]
pub struct Line {
    step: usize,
    now: u16,
    last: u16,
    same: u8,
    /// Bit k: link k is closed.
    pub closed: u16,
    /// It has been read completely, and three times the same.
    pub sure: bool,
}
impl Line {
    /// For the register "configuration" of the TCA9555 (its outputs are all 0): one pin is an output, the rest are inputs with a resistor to 3.3 V.
    pub fn ask(&self) -> [u8; 2] {
        (!(1u16 << input_of(self.step))).to_le_bytes()
    }
    /// The 16 inputs, after `ask` was written.
    pub fn answer(&mut self, inputs: [u8; 2]) {
        let low = !u16::from_le_bytes(inputs);
        self.now |= (low >> input_of(self.step + 1) & 1) << self.step;
        self.step += 1;
        if self.step == TAPS - 1 {
            self.same = if self.now == self.last { (self.same + 1).min(3) } else { 1 };
            if self.same == 3 {
                (self.closed, self.sure) = (self.now, true);
            }
            (self.last, self.now, self.step) = (self.now, 0, 0);
        }
    }
    pub fn links(&self) -> u32 {
        self.closed.count_ones()
    }
}

/// The ten golden areas, in the order in which the program reads them.
pub const GOLD: [(&str, Part); 10] = [
    ("crown", Part::Crown),
    ("crown_2", Part::Crown),
    ("crown_3", Part::Crown),
    ("heart", Part::Heart),
    ("glove_L", Part::GloveL),
    ("glove_R", Part::GloveR),
    ("boot_L", Part::BootL),
    ("boot_L_2", Part::BootL),
    ("boot_R", Part::BootR),
    ("boot_R_2", Part::BootR),
];
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Feel {
    Press(Part),
    /// The head for two seconds: the game.
    Play,
    /// The head and the heart together for two seconds: sound on or off.
    Mute,
}
/// Turns the numbers of the touch pins into touches. A finger makes the number of its pin bigger.
pub struct Skin {
    /// What each pin says when nobody touches it. It follows slowly.
    base: [f32; 10],
    seen: u32,
    on: Option<Part>,
    maybe: (Option<Part>, u8),
    held: f32,
    both: f32,
    done: bool,
}
/// Seconds between two readings.
pub const TOUCH_EVERY: f32 = 0.02;
impl Skin {
    pub const fn new() -> Self {
        Skin { base: [0.; 10], seen: 0, on: None, maybe: (None, 0), held: 0., both: 0., done: false }
    }
    /// The part under the finger.
    pub fn on(&self) -> Option<Part> {
        self.on
    }
    /// Call it every `TOUCH_EVERY` seconds.
    pub fn read(&mut self, raw: [u32; 10]) -> Option<Feel> {
        const LEARN: u32 = 25;
        if self.seen < LEARN {
            self.seen += 1;
            (0..10).for_each(|k| self.base[k] += (raw[k] as f32 - self.base[k]) / self.seen as f32);
            return None;
        }
        let more: [f32; 10] = core::array::from_fn(|k| raw[k] as f32 - self.base[k]);
        // 6 % more is a finger, 3 % keeps it. Of all, the one that changed most
        let limit = if self.on.is_some() { 0.03 } else { 0.06 };
        let base = self.base;
        let over = |k: usize| more[k] > base[k] * limit && base[k] > 0.;
        let top = (0..10).filter(|k| over(*k)).max_by(|a, b| more[*a].total_cmp(&more[*b]));
        let now = top.map(|k| GOLD[k].1);
        // when nobody is there, or after 12 seconds of the same, that is the new rest
        for k in 0..10 {
            let slow = if more[k] < 0. { 0.05 } else if now.is_none() { 0.01 } else if self.held > 12. { 0.05 } else { 0. };
            self.base[k] += more[k] * slow;
        }
        self.maybe = if now == self.maybe.0 { (now, (self.maybe.1 + 1).min(9)) } else { (now, 1) };
        let best = |p: Part| (0..10).filter(|k| GOLD[*k].1 == p && over(*k)).map(|k| more[k]).fold(0., f32::max);
        let (c, h) = (best(Part::Crown), best(Part::Heart));
        let pair = c > 0. && h > 0. && c.min(h) > 0.3 * c.max(h);
        self.both = if pair { self.both + TOUCH_EVERY } else { 0. };
        if pair && self.both > 2. && !self.done {
            self.done = true;
            return Some(Feel::Mute);
        }
        if self.maybe.1 >= 2 && now != self.on && !(pair && self.on.is_some()) {
            (self.on, self.held) = (now, 0.);
            if now.is_none() {
                self.done = false;
            }
            return now.filter(|_| !self.done).map(Feel::Press);
        }
        if self.on.is_some() {
            self.held += TOUCH_EVERY;
            if self.on == Some(Part::Crown) && !pair && self.held > 2. && !self.done {
                self.done = true;
                return Some(Feel::Play);
            }
        }
        None
    }
}
impl Default for Skin {
    fn default() -> Self {
        Self::new()
    }
}

/// Does it lie down? "Up" is the way that was up when the power came on.
#[derive(Default)]
pub struct Balance {
    up: [f32; 3],
    now: [f32; 3],
    seen: u32,
    time: f32,
    pub lying: bool,
    pub dizzy: bool,
}
impl Balance {
    /// Three numbers of the sensor, every `d` seconds.
    pub fn read(&mut self, v: [f32; 3], d: f32) {
        const LEARN: u32 = 10;
        if self.seen < LEARN {
            self.seen += 1;
            (0..3).for_each(|k| self.up[k] += v[k] / LEARN as f32);
            self.now = self.up;
            return;
        }
        (0..3).for_each(|k| self.now[k] += (v[k] - self.now[k]) * (d * 12.).min(1.));
        let dot = |a: &[f32; 3], b: &[f32; 3]| a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
        let long = libm::sqrtf(dot(&self.up, &self.up) * dot(&self.now, &self.now));
        if long <= 0. {
            return;
        }
        let c = dot(&self.up, &self.now) / long;
        let other = if self.lying { c > 0.9659 } else { c < 0.9397 }; // back within 15 degrees, or gone 20
        self.time = if other { self.time + d } else { 0. };
        if self.time >= 0.3 {
            (self.lying, self.time) = (!self.lying, 0.);
        }
        self.dizzy = self.lying && c < 0.5; // more than 60 degrees
    }
}
