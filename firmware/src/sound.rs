//! Core 1: makes the sound while it plays, and gives it to the amplifier
//! MAX98357A on I2S. It gets orders from core 0 and tells where the tune is.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use core::cell::RefCell;
use core::sync::atomic::{AtomicU32, Ordering::Relaxed};
use critical_section::Mutex;
use polygon_figure::tune::{LOOP, RATE, STEPS};
use polygon_figure::{Blip, Sound, Tune};

/// Bytes in the queue to the amplifier: 32 ms.
pub const QUEUE: usize = 4096;
/// Samples made at once: 4 ms.
const CHUNK: usize = 128;
/// Silent for so many samples, the amplifier goes off, and with it its hiss.
const REST: u32 = RATE * 2;

/// Four little sounds can wait; more do not come in 4 ms.
static BLIPS: Mutex<RefCell<[Option<Sound>; 4]>> = Mutex::new(RefCell::new([None; 4]));
/// How loud the four voices are, and all together: f32 as bits.
pub static VOICES: [AtomicU32; 4] = [const { AtomicU32::new(0) }; 4];
pub static VOLUME: AtomicU32 = AtomicU32::new(0);
/// The sample of the tune that can be heard now.
static AT: AtomicU32 = AtomicU32::new(0);
/// For the report: how often the queue ran dry, and the longest time for one chunk in microseconds.
pub static DRY: AtomicU32 = AtomicU32::new(0);
pub static LONGEST: AtomicU32 = AtomicU32::new(0);
/// The loudest sample, up to 32767.
#[cfg(feature = "bare")]
pub static PEAK: AtomicU32 = AtomicU32::new(0);

pub fn blip(s: Sound) {
    critical_section::with(|cs| {
        let mut o = BLIPS.borrow(cs).borrow_mut();
        if let Some(e) = o.iter_mut().find(|e| e.is_none()) {
            *e = Some(s);
        }
    });
}
/// Where the tune is, in eighths.
pub fn heard() -> f32 {
    AT.load(Relaxed) as f32 * (STEPS as f32 / LOOP as f32)
}

/// Where the samples go: the amplifier, or nowhere.
pub trait Out {
    /// Free bytes in the queue.
    fn free(&mut self) -> usize;
    fn push(&mut self, bytes: &[u8]);
    fn amplifier(&mut self, on: bool);
}

pub fn play(mut out: impl Out) -> ! {
    let mut tune = Tune::new();
    let mut blips: [Option<Blip>; 4] = [None; 4];
    let mut made = [0f32; CHUNK];
    let mut bytes = [0u8; CHUNK * 4];
    let (mut loud, mut rest) = (0.0, REST);
    loop {
        let free = out.free();
        if free < CHUNK * 4 {
            continue;
        }
        let t = esp_hal::time::Instant::now();
        let new = critical_section::with(|cs| core::mem::take(&mut *BLIPS.borrow(cs).borrow_mut()));
        for s in new.into_iter().flatten() {
            // if all four places are taken, the first one ends early
            let k = blips.iter().position(|b| b.is_none()).unwrap_or(0);
            blips[k] = Some(Blip::new(s));
        }
        let voices: [f32; 4] = core::array::from_fn(|k| f32::from_bits(VOICES[k].load(Relaxed)));
        let want = f32::from_bits(VOLUME.load(Relaxed));
        let on = want > 0.0 && (voices != [0.0; 4] || blips.iter().any(|b| b.is_some()));
        if on && rest >= REST {
            out.amplifier(true);
        }
        rest = if on { 0 } else { rest.saturating_add(CHUNK as u32) };
        if (REST..REST + CHUNK as u32).contains(&rest) {
            out.amplifier(false);
        }
        tune.voices(voices);
        if rest < REST {
            tune.play(&mut made);
        } else {
            made.fill(0.0);
        }
        for b in blips.iter_mut() {
            if let Some(p) = b {
                made.iter_mut().zip(&mut *p).for_each(|(o, v)| *o += v);
                if p.is_empty() {
                    *b = None;
                }
            }
        }
        // what is made now is heard after all that waits
        let waiting = ((QUEUE - free.min(QUEUE)) / 4 + CHUNK) as u32;
        AT.store((tune.at() + LOOP - waiting) % LOOP, Relaxed);
        for (v, b) in made.iter().zip(bytes.chunks_exact_mut(4)) {
            loud += (want - loud) * 0.002;
            let v = ((v * loud).clamp(-1.0, 1.0) * 32767.0) as i16;
            #[cfg(feature = "bare")]
            PEAK.fetch_max(v.unsigned_abs() as u32, Relaxed);
            let v = v.to_le_bytes();
            b.copy_from_slice(&[v[0], v[1], v[0], v[1]]); // both sides the same, the amplifier takes the left one
        }
        LONGEST.fetch_max(t.elapsed().as_micros() as u32, Relaxed);
        out.push(&bytes);
    }
}
