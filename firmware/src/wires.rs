//! The two chips on the I2C wires: the TCA9555 reads the line along the edges,
//! the BMA456 knows which way is down. The names behind the pins are the nets of
//! the schematic (tools/check_pins.py compares them).
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use esp_hal::i2c::master::{Config, I2c, SoftwareTimeout};
use esp_hal::peripherals as p;
use esp_hal::time::{Duration, Instant, Rate};
use esp_hal::Blocking;
use polygon_figure::senses::Line;

const EDGES: u8 = 0x20;
const TILT: u8 = 0x18;

pub struct Board {
    i2c: I2c<'static, Blocking>,
    pub edges: bool,
    pub tilt: bool,
    asked: bool,
}
impl Board {
    pub fn new(i2c: p::I2C0<'static>, sda: p::GPIO38<'static> /* I2C_SDA */, scl: p::GPIO39<'static> /* I2C_SCL */) -> Self {
        let c = Config::default().with_frequency(Rate::from_khz(400)).with_software_timeout(SoftwareTimeout::Transaction(Duration::from_millis(5)));
        let mut i2c = I2c::new(i2c, c).unwrap().with_sda(sda).with_scl(scl);
        // all outputs of the TCA9555 are 0, but all pins are inputs until `Line` asks
        let edges = i2c.write(EDGES, &[6, 0xFF, 0xFF]).is_ok() && i2c.write(EDGES, &[2, 0, 0]).is_ok();
        // BMA456: awake, 100 readings a second, 2 g, on. Only the plain numbers are used, so it needs no program of its own (Bosch says so in its forum)
        let mut id = [0];
        let tilt = i2c.write_read(TILT, &[0x00], &mut id).is_ok() && id[0] == 0x16;
        if tilt {
            for (r, v) in [(0x7C, 0x00), (0x40, 0xA8), (0x41, 0x00), (0x7D, 0x04)] {
                let _ = i2c.write(TILT, &[r, v]);
                let t = Instant::now();
                while t.elapsed() < Duration::from_millis(1) {}
            }
        }
        Board { i2c, edges, tilt, asked: false }
    }
    /// The answer to the last question, and the next question. A pin has until the next call to follow.
    pub fn line(&mut self, l: &mut Line) {
        if !self.edges {
            return;
        }
        let mut v = [0; 2];
        if self.asked && self.i2c.write_read(EDGES, &[0], &mut v).is_ok() {
            l.answer(v);
        }
        let [a, b] = l.ask();
        self.asked = self.i2c.write(EDGES, &[6, a, b]).is_ok();
    }
    pub fn gravity(&mut self) -> Option<[f32; 3]> {
        let mut v = [0; 6];
        (self.tilt && self.i2c.write_read(TILT, &[0x12], &mut v).is_ok()).then(|| core::array::from_fn(|k| i16::from_le_bytes([v[2 * k], v[2 * k + 1]]) as f32))
    }
}
