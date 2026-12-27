//! The figure in a browser: the same face, tune, game and moods as on the
//! board. The page shows the body, plays the samples and passes the touches on.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

use polygon_figure::face::{self, Rgb, GRID, MOST};
use polygon_figure::tune::{LOOP, RATE};
use polygon_figure::{Blip, Figure, Part, Sound, State, Tune};

static mut FIGURE: Figure = Figure::new(1);
static mut VOICE: [f32; LOOP as usize] = [0.; LOOP as usize];
static mut DOTS: [Rgb; MOST * MOST] = [[0; 3]; MOST * MOST];
static mut RGBA: [u8; MOST * MOST * 4] = [255; MOST * MOST * 4];
static mut TELL: [f32; 16] = [0.; 16];

macro_rules! the {
    // SAFETY: a page has one thread, and no function here calls another one of them.
    ($x:ident) => { unsafe { &mut *core::ptr::addr_of_mut!($x) } };
}

#[no_mangle]
pub extern "C" fn rate() -> u32 {
    RATE
}
/// Samples in the tune.
#[no_mangle]
pub extern "C" fn length() -> u32 {
    LOOP
}
/// Voice `k` of the tune, once from the beginning to the end. It fits together as a loop.
#[no_mangle]
pub extern "C" fn voice(k: usize) -> *const f32 {
    let mut t = Tune::new();
    t.only(k & 3);
    let v = the!(VOICE);
    t.play(v); // the end of the last notes sounds into the beginning
    t.play(v);
    v.as_ptr()
}
/// Little sound `k`: 0 to 6 the parts, 7 an edge closes, 8 down, 9 up. Its length; the samples are where `voice` puts them.
#[no_mangle]
pub extern "C" fn blip(k: usize) -> usize {
    let s = match k {
        0..=6 => Sound::Part(Part::ALL[k]),
        8 => Sound::Down,
        9 => Sound::Up,
        _ => Sound::Seal,
    };
    let v = the!(VOICE);
    Blip::new(s).zip(v.iter_mut()).map(|(s, o)| *o = s).count()
}
#[no_mangle]
pub extern "C" fn samples() -> *const f32 {
    the!(VOICE).as_ptr()
}

#[no_mangle]
pub extern "C" fn begin(seed: u32) {
    *the!(FIGURE) = Figure::new(seed);
}
/// `n` of the 15 links are closed.
#[no_mangle]
pub extern "C" fn links(n: u32) {
    the!(FIGURE).links(n, true);
}
#[no_mangle]
pub extern "C" fn press(part: usize) {
    if let Some(p) = Part::ALL.get(part) {
        the!(FIGURE).press(*p);
    }
}
#[no_mangle]
pub extern "C" fn play(on: bool) {
    the!(FIGURE).play(on);
}
#[no_mangle]
pub extern "C" fn lie(down: bool) {
    the!(FIGURE).lie(down);
}
#[no_mangle]
pub extern "C" fn dizzy(on: bool) {
    the!(FIGURE).dizzy(on);
}
#[no_mangle]
pub extern "C" fn stay() {
    the!(FIGURE).stay();
}
#[no_mangle]
pub extern "C" fn cheer() {
    the!(FIGURE).cheer();
}
/// `d` seconds are gone. `beat`: where the tune is, in eighths, or less than 0 when nobody hears it.
/// Gives back 16 numbers: generation, gx, gy, blink, mouth, mood, light, lit part or -1, game (0 off, 1 shows, 2 you,
/// 3 good), parts in the game, score, the four voices.
#[no_mangle]
pub extern "C" fn tick(d: f32, beat: f32) -> *const f32 {
    let f = the!(FIGURE);
    f.tick(d, (beat >= 0.).then_some(beat));
    let (a, v, t) = (f.face(), f.voices(), the!(TELL));
    let state = match f.game.state {
        State::Off => 0,
        State::Show => 1,
        State::You => 2,
        State::Good => 3,
    };
    let lit = f.lit().and_then(|p| Part::ALL.iter().position(|q| *q == p)).map_or(-1., |k| k as f32);
    *t = [f.gen as f32, a.gx, a.gy, a.blink, a.mouth, a.mood as u8 as f32, f.light(), lit, state as f32, f.game.parts().len() as f32, f.score as f32, v[0], v[1], v[2], v[3], 0.];
    t.as_ptr()
}
/// The next sound to play, numbered as in `blip`, or -1.
#[no_mangle]
pub extern "C" fn sound() -> i32 {
    match the!(FIGURE).sound() {
        None => -1,
        Some(Sound::Part(p)) => Part::ALL.iter().position(|q| *q == p).unwrap_or(0) as i32,
        Some(Sound::Seal) => 7,
        Some(Sound::Down) => 8,
        Some(Sound::Up) => 9,
    }
}
/// Dots in a row of the face now.
#[no_mangle]
pub extern "C" fn grid() -> usize {
    GRID[the!(FIGURE).gen]
}
/// Draws the face. n x n dots, red, green, blue, 255.
#[no_mangle]
pub extern "C" fn face() -> *const u8 {
    paint(the!(FIGURE).gen)
}
/// The same face in generation `gen`, 0 to 3.
#[no_mangle]
pub extern "C" fn face_of(gen: usize) -> *const u8 {
    paint(gen & 3)
}
fn paint(gen: usize) -> *const u8 {
    let dots = the!(DOTS);
    face::draw(gen, &the!(FIGURE).face(), dots);
    let n = GRID[gen];
    for (d, o) in dots[..n * n].iter().zip(the!(RGBA).chunks_mut(4)) {
        o[..3].copy_from_slice(d);
    }
    the!(RGBA).as_ptr()
}

#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    core::arch::wasm32::unreachable()
}
