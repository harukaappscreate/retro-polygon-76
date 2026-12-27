//! The face: ST7789VI, 240 x 240, SPI at 40 MHz (NHD-1.5-240240AF-CSXP), its
//! cable at the bottom. The face goes out one row of its grid after the other.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use esp_hal::dma::DmaTxBuf;
use esp_hal::gpio::Output;
use esp_hal::spi::master::SpiDma;
use esp_hal::time::{Duration, Instant};
use esp_hal::Blocking;
use polygon_figure::face::{Rgb, GRID};

pub const SIDE: usize = 240;
/// Bytes sent at once: eight lines, 0.8 ms.
pub const PART_BYTES: usize = SIDE * 8 * 2;

pub struct Lcd {
    spi: SpiDma<'static, Blocking>,
    dc: Output<'static>,
    rst: Output<'static>,
    out: [u8; PART_BYTES],
}

fn pause(ms: u64) {
    let t = Instant::now();
    while t.elapsed() < Duration::from_millis(ms) {}
}

impl Lcd {
    pub fn new(spi: SpiDma<'static, Blocking>, rx: esp_hal::dma::DmaRxBuf, tx: DmaTxBuf, dc: Output<'static>, rst: Output<'static>) -> Self {
        Lcd { spi: spi.with_buffers(rx, tx), dc, rst, out: [0; PART_BYTES] }
    }
    fn cmd(&mut self, c: u8, data: &[u8]) {
        self.dc.set_low();
        let _ = self.spi.write(&[c]);
        self.dc.set_high();
        if !data.is_empty() {
            let _ = self.spi.write(data);
        }
    }

    pub fn init(&mut self) {
        self.rst.set_high();
        pause(5);
        self.rst.set_low();
        pause(20);
        self.rst.set_high();
        pause(150);
        self.cmd(0x11, &[]); // sleep out
        pause(120);
        self.round(false);
        self.cmd(0x3A, &[0x55]); // 16 bits for a dot
        // The numbers of the panel's maker for its own test program.
        self.cmd(0xB2, &[0x0C, 0x0C, 0x00, 0x33, 0x33]);
        self.cmd(0xB7, &[0x35]);
        self.cmd(0xBB, &[0x2B]);
        self.cmd(0xC0, &[0x2C]);
        self.cmd(0xC2, &[0x01, 0xFF]);
        self.cmd(0xC3, &[0x11]);
        self.cmd(0xC4, &[0x20]);
        self.cmd(0xC6, &[0x0F]); // 60 Hz
        self.cmd(0xD0, &[0xA4, 0xA1]);
        self.cmd(0xE0, &[0xD0, 0x00, 0x05, 0x0E, 0x15, 0x0D, 0x37, 0x43, 0x47, 0x09, 0x15, 0x12, 0x16, 0x19]);
        self.cmd(0xE1, &[0xD0, 0x00, 0x05, 0x0D, 0x0C, 0x06, 0x2D, 0x44, 0x40, 0x0E, 0x1C, 0x18, 0x16, 0x19]);
        self.cmd(0x21, &[]); // the other way round, as this kind of panel (IPS) wants it
    }
    /// Turns the picture by half a turn. The chip has 320 lines and the glass 240: the first line moves by 80 then.
    pub fn round(&mut self, on: bool) {
        self.cmd(0x36, &[if on { 0xC0 } else { 0x00 }]);
        let y = if on { 80u16 } else { 0 };
        let (a, b) = (y.to_be_bytes(), (y + SIDE as u16 - 1).to_be_bytes());
        self.cmd(0x2A, &[0, 0, 0, SIDE as u8 - 1]);
        self.cmd(0x2B, &[a[0], a[1], b[0], b[1]]);
    }
    pub fn on(&mut self) {
        self.cmd(0x29, &[]);
    }

    /// Row `j` of the face, each dot as a square, not softened. Rows come in order, from 0.
    pub fn row(&mut self, gen: usize, j: usize, dots: &[Rgb]) {
        if j == 0 {
            self.cmd(0x2C, &[]);
        }
        let n = GRID[gen];
        for x in 0..SIDE {
            let [r, g, b] = dots[x * n / SIDE].map(|v| v as u16);
            let c = r >> 3 << 11 | g >> 2 << 5 | b >> 3;
            self.out[2 * x..2 * x + 2].copy_from_slice(&c.to_be_bytes());
        }
        // the lines y with y * n / SIDE == j
        let first = |j: usize| (j * SIDE).div_ceil(n);
        let mut lines = first(j + 1) - first(j);
        for k in 1..lines.min(8) {
            self.out.copy_within(..2 * SIDE, k * 2 * SIDE);
        }
        while lines > 0 {
            let k = lines.min(8);
            let _ = self.spi.write(&self.out[..k * 2 * SIDE]);
            lines -= k;
        }
    }
}
