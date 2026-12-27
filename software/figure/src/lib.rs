//! RETRO POLYGON 76: what the figure thinks. The same program runs on the
//! ESP32-S3 in its head and in the browser.
//!
//! - `face`: the face in four generations
//! - `tune`: the tune in four voices, and the little sounds
//! - `senses`: which edges are closed, which gold is touched, does it lie down
//! - here: what it does with all that, and the game "copy me"
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

pub mod face;
pub mod senses;
pub mod tune;

pub use face::{Face, Mood};
pub use tune::{Blip, Sound, Tune};

/// What can be touched. L and R are left and right as you look at the figure.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Part {
    Crown,
    Heart,
    GloveL,
    GloveR,
    BootL,
    BootR,
    Ear,
}
use Part::*;
impl Part {
    pub const ALL: [Part; 7] = [Crown, Heart, GloveL, GloveR, BootL, BootR, Ear];
    /// Where the eyes go.
    fn look(self) -> (f32, f32) {
        match self {
            Crown | Ear => (0., 1.),
            Heart => (0., -0.7),
            GloveL => (-1., -0.1),
            GloveR => (1., -0.1),
            BootL => (-0.8, -1.),
            BootR => (0.8, -1.),
        }
    }
}

/// The 15 links of the line along the edges make the generation.
pub fn generation(links: u32) -> usize {
    match links {
        0..=2 => 0,
        3..=5 => 1,
        6..=14 => 2,
        _ => 3,
    }
}

/// The game: it looks at parts of its body, you touch the same ones. Each time there is one more.
pub struct Game {
    parts: [Part; 64],
    len: usize,
    at: usize,
    pub state: State,
}
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum State {
    Off,
    /// It shows.
    Show,
    /// Your turn.
    You,
    /// All right, the next one comes.
    Good,
}
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Hit {
    Right,
    Round,
    Miss,
}
impl Game {
    pub const fn new() -> Self {
        Game { parts: [Crown; 64], len: 0, at: 0, state: State::Off }
    }
    pub fn parts(&self) -> &[Part] {
        &self.parts[..self.len]
    }
    pub fn start(&mut self, chance: impl FnMut() -> f32) {
        self.len = 0;
        self.next(chance);
    }
    /// One more, never the same twice. `chance`: 0 to 1.
    pub fn next(&mut self, mut chance: impl FnMut() -> f32) {
        if self.len < self.parts.len() {
            let k = loop {
                let k = Part::ALL[(chance() * 6.) as usize % 6];
                if self.len == 0 || k != self.parts[self.len - 1] {
                    break k;
                }
            };
            self.parts[self.len] = k;
            self.len += 1;
        }
        (self.at, self.state) = (0, State::Show);
    }
    pub fn press(&mut self, k: Part) -> Hit {
        if k != self.parts[self.at] {
            self.state = State::Off;
            return Hit::Miss;
        }
        self.at += 1;
        if self.at < self.len {
            return Hit::Right;
        }
        self.state = State::Good;
        Hit::Round
    }
}
impl Default for Game {
    fn default() -> Self {
        Self::new()
    }
}

/// Nobody has touched it for so long: it falls asleep.
const SLEEP: f32 = 180.;

pub struct Figure {
    pub game: Game,
    /// The parts it got right in the last game.
    pub score: usize,
    /// 0 to 3
    pub gen: usize,
    face: Face,
    to: (f32, f32),
    look: f32,
    mood: f32,
    next_blink: f32,
    show: f32,
    shown: usize,
    rise: f32,
    /// The part that it looks at in the game, or that was touched, and for how long still.
    lit: Option<(Part, f32)>,
    links: u32,
    lying: bool,
    dizzy: bool,
    alone: f32,
    light: f32,
    chance: u32,
    sounds: [Option<Sound>; 4],
}

impl Figure {
    /// `seed`: any number, a different one each time.
    pub const fn new(seed: u32) -> Self {
        Figure {
            game: Game::new(),
            score: 0,
            gen: 0,
            face: Face { gx: 0., gy: 0., blink: 0., mouth: 0., mood: Mood::Calm },
            to: (0., 0.),
            look: 0.,
            mood: 0.,
            next_blink: 3.,
            show: 0.,
            shown: 0,
            rise: 0.,
            lit: None,
            links: 0,
            lying: false,
            dizzy: false,
            alone: 0.,
            light: 0.,
            chance: seed | 1,
            sounds: [None; 4],
        }
    }
    fn chance(&mut self) -> f32 {
        // xorshift
        self.chance ^= self.chance << 13;
        self.chance ^= self.chance >> 17;
        self.chance ^= self.chance << 5;
        (self.chance >> 8) as f32 / 16_777_216.
    }
    fn say(&mut self, s: Sound) {
        if let Some(e) = self.sounds.iter_mut().find(|e| e.is_none()) {
            *e = Some(s);
        }
    }
    /// The sounds to play now, each only once.
    pub fn sound(&mut self) -> Option<Sound> {
        let s = self.sounds[0];
        self.sounds.rotate_left(1);
        self.sounds[3] = None;
        s
    }
    fn feel(&mut self, m: Mood, seconds: f32) {
        (self.face.mood, self.mood) = (m, seconds);
    }
    fn turn_to(&mut self, k: Part, seconds: f32) {
        (self.to, self.look) = (k.look(), seconds);
        self.lit = Some((k, seconds.min(0.5)));
    }
    pub fn face(&self) -> Face {
        self.face
    }
    pub fn lit(&self) -> Option<Part> {
        self.lit.map(|l| l.0)
    }
    /// 0 to 1: the light of the display, and of the tune.
    pub fn light(&self) -> f32 {
        self.light
    }
    /// How loud the four voices are: one more with each generation, soft in the game and when it lies down.
    pub fn voices(&self) -> [f32; 4] {
        let v = if self.game.state != State::Off || self.lying { 0.12 } else { 0.8 } * self.light;
        core::array::from_fn(|k| if k <= self.gen { v } else { 0. })
    }

    /// So many of the 15 links are closed. The generation follows, one step every 0.8 seconds, or at once.
    pub fn links(&mut self, n: u32, at_once: bool) {
        if n > self.links && self.rise > 0. {
            self.say(Sound::Seal);
        }
        if n != self.links {
            self.alone = 0.;
        }
        self.links = n;
        if at_once {
            self.gen = generation(n);
        }
    }
    /// A finger on the gold.
    pub fn press(&mut self, k: Part) {
        let asleep = self.light < 0.5 && self.alone > SLEEP;
        self.alone = 0.;
        if asleep {
            self.feel(Mood::Happy, 1.2);
            return;
        }
        match self.game.state {
            State::You => {
                let k = if k == Ear { Crown } else { k }; // the ears belong to the head
                self.say(Sound::Part(k));
                self.turn_to(k, 0.45);
                match self.game.press(k) {
                    Hit::Right => {}
                    Hit::Round => {
                        self.score = self.game.len;
                        self.feel(Mood::Happy, 0.9);
                        self.show = 1.1;
                    }
                    Hit::Miss => {
                        self.score = self.game.len - 1;
                        self.feel(Mood::Wow, 1.2);
                    }
                }
            }
            State::Off => {
                self.say(Sound::Part(k));
                self.turn_to(k, 0.9);
                if matches!(k, Heart | Crown) {
                    self.feel(Mood::Happy, 1.3);
                } else {
                    self.feel(Mood::Calm, 0.);
                    self.face.mouth = 1.;
                }
            }
            _ => {}
        }
    }
    pub fn play(&mut self, on: bool) {
        self.alone = 0.;
        if !on {
            self.game.state = State::Off;
        } else if !self.lying {
            let mut c = self.chance;
            self.game.start(|| {
                c = c.wrapping_mul(1_103_515_245).wrapping_add(12_345);
                (c >> 8 & 0xFFFF) as f32 / 65_536.
            });
            self.chance = c | 1;
            (self.show, self.shown, self.score) = (1.2, 0, 0);
        }
    }
    /// It lies down, or stands again.
    pub fn lie(&mut self, down: bool) {
        if down != self.lying {
            self.lying = down;
            self.alone = 0.;
            self.say(if down { Sound::Down } else { Sound::Up });
            if down {
                self.game.state = State::Off;
            } else {
                self.dizzy = false;
                self.feel(Mood::Happy, 1.2);
            }
        }
    }
    /// So far that its eyes turn into crosses.
    pub fn dizzy(&mut self, on: bool) {
        self.dizzy = on;
    }
    /// Somebody is there, even if no gold was touched.
    pub fn stay(&mut self) {
        self.alone = 0.;
    }
    /// It is whole.
    pub fn cheer(&mut self) {
        self.feel(Mood::Happy, 1.6);
        self.say(Sound::Part(Crown));
    }

    /// `d` seconds have gone. `beat`: how many eighths of the tune are over, or `None` when nobody hears it.
    pub fn tick(&mut self, d: f32, beat: Option<f32>) {
        let f = |a: &mut f32, to: f32, k: f32| *a = if (to - *a).abs() < 0.004 { to } else { *a + (to - *a) * (d * k).min(1.) };
        // up through the generations after the power comes on
        self.rise += d;
        let want = generation(self.links);
        if self.gen > want {
            self.gen = want;
        } else if self.gen < want && self.rise > 0.8 {
            self.rise = 0.001;
            self.gen += 1;
            if self.gen == 3 {
                self.cheer();
            }
        }
        // the light
        self.alone += d;
        if self.alone > SLEEP && self.game.state == State::Off {
            self.light = (self.light - d / 2.).max(0.);
        } else {
            self.light = (self.light + d / 0.3).min(1.);
        }
        if self.game.state != State::Off && self.alone > 30. {
            self.game.state = State::Off;
        }
        if self.dizzy {
            self.feel(Mood::Dizzy, 0.3);
        }
        // the game
        match self.game.state {
            State::Show => {
                self.show -= d;
                if self.show <= 0. {
                    if self.shown < self.game.len {
                        let k = self.game.parts[self.shown];
                        self.say(Sound::Part(k));
                        self.turn_to(k, 0.5);
                        (self.show, self.shown) = (0.72, self.shown + 1);
                    } else {
                        (self.game.state, self.shown) = (State::You, 0);
                    }
                    self.alone = 0.;
                }
            }
            State::Good => {
                self.show -= d;
                if self.show <= 0. {
                    let mut c = [0.; 16];
                    c.iter_mut().for_each(|c| *c = self.chance());
                    let mut c = c.into_iter().cycle();
                    self.game.next(|| c.next().unwrap_or(0.));
                    (self.show, self.shown) = (0.35, 0);
                }
            }
            _ => {}
        }
        // moods and eyes
        if self.mood > 0. {
            self.mood -= d;
            if self.mood <= 0. {
                self.face.mood = Mood::Calm;
            }
        }
        if let Some((k, t)) = self.lit {
            self.lit = (t > d).then_some((k, t - d));
        }
        if self.look > 0. {
            self.look -= d;
            if self.look <= 0. {
                self.to = (0., 0.);
            }
        }
        f(&mut self.face.gx, self.to.0, 14.);
        f(&mut self.face.gy, self.to.1, 14.);
        self.next_blink -= d;
        self.face.blink = if self.next_blink < 0. { libm::sinf((-self.next_blink / 0.18).min(1.) * core::f32::consts::PI) } else { 0. };
        if self.next_blink < -0.18 {
            self.next_blink = 2.5 + self.chance() * 4.;
            if self.chance() < 0.3 && self.look <= 0. && self.game.state == State::Off {
                self.to = (self.chance() * 1.6 - 0.8, self.chance() * 0.8 - 0.4);
                self.look = 1.1;
            }
        }
        // the mouth sings the first voice
        self.face.mouth = (self.face.mouth - d * 2.2).max(0.);
        if let (Some(q), State::Off, Mood::Calm, false) = (beat, self.game.state, self.face.mood, self.lying) {
            let i = q as usize % tune::STEPS as usize;
            if tune::LEAD[i] != 0 {
                let held = tune::LEAD[..=i].iter().rev().take_while(|n| **n == 1).count() as f32;
                self.face.mouth = self.face.mouth.max(0.5 * libm::expf(-(held + q - libm::floorf(q)) * 1.1) * self.light);
            }
        }
    }
}
