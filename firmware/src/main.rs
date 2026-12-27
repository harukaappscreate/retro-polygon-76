//! RETRO POLYGON 76: the firmware.
//!
//! Core 0 feels the gold, the edges and which way is up, thinks, and draws the
//! face. Core 1 makes the sound. What the figure does is in ../software/figure,
//! the same as on the browser page.
//!
//! Text on the USB port and on GPIO 43 (115200 baud) tells what goes on. It
//! listens too: c h 1 2 3 4 = head, heart, left and right hand, left and right
//! foot; g = game, m = sound on or off, + - = volume, r = turns the picture,
//! e = the edges, t = the numbers of the touch pins, ? = the face.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]
#![no_main]

#[cfg(not(feature = "bare"))]
mod display;
mod serial;
mod sound;
#[cfg(not(feature = "bare"))]
mod touch;
#[cfg(not(feature = "bare"))]
mod wires;

use core::fmt::Write as _;
use core::sync::atomic::Ordering::Relaxed;
use esp_hal::clock::CpuClock;
use esp_hal::main;
use esp_hal::system::{CpuControl, Stack};
use esp_hal::time::Instant;
use polygon_figure::face::{self, Face, Rgb, GRID, MOST};
use polygon_figure::{Figure, Part, State};
use serial::Serial;

esp_bootloader_esp_idf::esp_app_desc!();

/// `true` if the face stands on its head. Try it first with the letter r.
#[cfg(not(feature = "bare"))]
const TURNED: bool = false;
/// Microseconds from one step to the next.
const STEP: u64 = 10_000;
static mut CORE1_STACK: Stack<16384> = Stack::new();

fn now() -> u64 {
    Instant::now().duration_since_epoch().as_micros()
}

/// What the rest of the program can ask the board for.
enum Ask<'a> {
    /// Every 10 ms, step `n`.
    Step(u32, &'a mut Figure, &'a mut Serial),
    /// Row j of the face.
    #[cfg_attr(feature = "bare", allow(dead_code))]
    Row(usize, usize, &'a [Rgb]),
    #[cfg_attr(feature = "bare", allow(dead_code))]
    Light(f32),
    #[cfg_attr(feature = "bare", allow(dead_code))]
    Letter(u8, &'a mut Serial),
}

#[main]
fn main() -> ! {
    let p = esp_hal::init(esp_hal::Config::default().with_cpu_clock(CpuClock::max()));
    let mut out = Serial::new(p.USB_DEVICE, p.UART0, p.GPIO43);
    let _ = writeln!(out, "\nRETRO POLYGON 76 {}", env!("CARGO_PKG_VERSION"));
    // SAFETY: used once.
    let stack = unsafe { &mut *core::ptr::addr_of_mut!(CORE1_STACK) };
    let mut cpu = CpuControl::new(p.CPU_CTRL);

    #[cfg(not(feature = "bare"))]
    {
        use display::{Lcd, PART_BYTES};
        use esp_hal::dma::DmaTxStreamBuf;
        use esp_hal::gpio::{AnyPin, DriveMode, Level, Output, OutputConfig};
        use esp_hal::i2s::master::{Channels, DataFormat, I2s, I2sTx, I2sTxDmaTransfer, TdmConfig};
        use esp_hal::ledc::{channel, channel::ChannelHW, channel::ChannelIFace, timer, timer::TimerIFace, LSGlobalClkSource, Ledc, LowSpeed};
        use esp_hal::rng::Rng;
        use esp_hal::spi::master::{Config, Spi};
        use esp_hal::time::Rate;
        use esp_hal::{dma_rx_buffer, dma_tx_buffer, dma_tx_stream_buffer, Blocking};
        use polygon_figure::senses::{Balance, Feel, Line, Skin, GOLD, TOUCH_EVERY};

        let pin = |pin, level| Output::new(pin, level, OutputConfig::default());
        let amp = pin(AnyPin::from(p.GPIO14), Level::Low); // AMP_EN

        // the light first: dark until there is a picture
        let mut ledc = Ledc::new(p.LEDC);
        ledc.set_global_slow_clock(LSGlobalClkSource::APBClk);
        let mut t = ledc.timer::<LowSpeed>(timer::Number::Timer0);
        t.configure(timer::config::Config { duty: timer::config::Duty::Duty10Bit, clock_source: timer::LSClockSource::APBClk, frequency: Rate::from_khz(25) }).unwrap();
        let mut bl = ledc.channel(
            channel::Number::Channel0,
            p.GPIO1, // LCD_BL
        );
        bl.configure(channel::config::Config { timer: &t, duty_pct: 0, drive_mode: DriveMode::PushPull }).unwrap();

        let spi = Spi::new(p.SPI2, Config::default().with_frequency(Rate::from_mhz(40)))
            .unwrap()
            .with_sck(p.GPIO42) // LCD_SCK
            .with_mosi(p.GPIO40) // LCD_MOSI
            .with_cs(p.GPIO44) // LCD_CS
            .with_dma(p.DMA_CH0);
        let dc = pin(AnyPin::from(p.GPIO41), Level::High); // LCD_DC
        let rst = pin(AnyPin::from(p.GPIO2), Level::High); // LCD_RST
        let mut lcd = Lcd::new(spi, dma_rx_buffer!(64).unwrap(), dma_tx_buffer!(PART_BYTES).unwrap(), dc, rst);
        lcd.init();
        let mut turned = TURNED;
        lcd.round(turned);

        /// The queue to the amplifier.
        struct Amp(Option<I2sTxDmaTransfer<'static, Blocking, DmaTxStreamBuf>>, Output<'static>);
        impl Amp {
            fn begin(&mut self, tx: I2sTx<'static, Blocking>, buf: DmaTxStreamBuf) {
                self.0 = tx.write(buf).ok();
            }
        }
        impl sound::Out for Amp {
            fn free(&mut self) -> usize {
                let Some(t) = self.0.as_mut() else { return 0 };
                if t.is_done() {
                    // It ran dry, and the clock of the amplifier has stopped: again.
                    sound::DRY.fetch_add(1, Relaxed);
                    let (tx, buf) = self.0.take().unwrap().stop();
                    self.begin(tx, buf);
                    return 0;
                }
                t.available_bytes()
            }
            fn push(&mut self, bytes: &[u8]) {
                if let Some(t) = self.0.as_mut() {
                    t.push(bytes);
                }
            }
            fn amplifier(&mut self, on: bool) {
                self.1.set_level(on.into());
            }
        }
        let tdm = TdmConfig::new_tdm_philips()
            .with_sample_rate(Rate::from_hz(polygon_figure::tune::RATE))
            .with_data_format(DataFormat::Data16Channel16)
            .with_channels(Channels::STEREO);
        let i2s = I2s::new(p.I2S0, p.DMA_CH1, tdm).unwrap();
        let tx = i2s
            .i2s_tx
            .with_bclk(p.GPIO47) // I2S_BCLK
            .with_ws(p.GPIO48) // I2S_LRC
            .with_dout(p.GPIO21) // I2S_DIN
            .build();
        let buf = dma_tx_stream_buffer!(sound::QUEUE, 512);
        let _core1 = cpu
            .start_app_core(stack, move || {
                let mut a = Amp(None, amp);
                a.begin(tx, buf);
                sound::play(a)
            })
            .unwrap();

        let mut board = wires::Board::new(p.I2C0, p.GPIO38, p.GPIO39);
        let gold = touch::Touch::new(p.GPIO10, p.GPIO7, p.GPIO9, p.GPIO13, p.GPIO8, p.GPIO6, p.GPIO12, p.GPIO11, p.GPIO4, p.GPIO5);
        let _ = writeln!(out, "reader of the edges: {}, tilt: {}", if board.edges { "found" } else { "NOT FOUND" }, if board.tilt { "found" } else { "NOT FOUND" });
        let (mut line, mut skin, mut balance) = (Line::default(), Skin::new(), Balance::default());
        let (mut told, mut closed, mut lit) = (u32::MAX, u16::MAX, false);
        run(&mut out, Figure::new(Rng::new().random()), |a| match a {
            Ask::Step(n, fig, out) => {
                board.line(&mut line);
                if line.sure && line.closed != closed {
                    closed = line.closed;
                    fig.links(line.links(), false);
                    let _ = writeln!(out, "edges: link 1 to 15 {:015b}, {} closed", closed.reverse_bits() >> 1, line.links());
                }
                // the touch pins need a moment after the power comes on
                if n % (TOUCH_EVERY * 100.) as u32 == 0 && n > 30 {
                    match skin.read(gold.read()) {
                        Some(Feel::Press(k)) => {
                            let _ = writeln!(out, "{k:?}");
                            fig.press(k);
                        }
                        Some(Feel::Play) => fig.play(fig.game.state == State::Off),
                        Some(Feel::Mute) => mute(),
                        None => {}
                    }
                }
                if n % 5 == 0 {
                    if let Some(v) = board.gravity() {
                        balance.read(v, 0.05);
                        fig.lie(balance.lying);
                        fig.dizzy(balance.dizzy);
                    }
                }
            }
            Ask::Row(gen, j, dots) => {
                lcd.row(gen, j, dots);
                if !lit && j + 1 == GRID[gen] {
                    lit = true;
                    lcd.on();
                }
            }
            Ask::Light(v) => {
                let duty = if lit { (v * v * 1023.) as u32 } else { 0 };
                if duty != told {
                    told = duty;
                    bl.set_duty_hw(duty);
                }
            }
            Ask::Letter(b'r', _) => {
                turned = !turned;
                lcd.round(turned);
            }
            Ask::Letter(b'e', out) => {
                let _ = writeln!(out, "link 1 to 15: {:015b}", line.closed.reverse_bits() >> 1);
            }
            Ask::Letter(b't', out) => {
                for (g, v) in GOLD.iter().zip(gold.read()) {
                    let _ = write!(out, "{} {v}  ", g.0);
                }
                let _ = writeln!(out);
            }
            _ => {}
        })
    }
    #[cfg(feature = "bare")]
    {
        /// Only takes the time, as the amplifier would.
        struct Nobody(u64, u64);
        impl sound::Out for Nobody {
            fn free(&mut self) -> usize {
                let gone = (now() - self.0) * polygon_figure::tune::RATE as u64 / 1_000_000 * 4;
                if gone > self.1 {
                    sound::DRY.fetch_add(1, Relaxed);
                    self.1 = gone;
                }
                sound::QUEUE - (self.1 - gone) as usize
            }
            fn push(&mut self, bytes: &[u8]) {
                self.1 += bytes.len() as u64;
            }
            fn amplifier(&mut self, _: bool) {}
        }
        let _core1 = cpu.start_app_core(stack, || sound::play(Nobody(now(), 0))).unwrap();
        let (mut k, mut wait) = (0, 0u32);
        run(&mut out, Figure::new(76), |a| {
            let Ask::Step(n, fig, out) = a else { return };
            // its edges close one after the other, as on the bench
            if n % 60 == 0 && n / 60 <= 15 {
                fig.links(n / 60, false);
            }
            if n == 1300 {
                fig.play(true);
            }
            // then it plays its game with itself: three rounds without a fault
            if fig.game.state == State::You {
                wait += 1;
                if wait % 30 == 0 {
                    let all = fig.game.parts();
                    let (len, good) = (all.len(), all[k]);
                    let p = if len == 4 && k == 3 { if good == Part::Heart { Part::Crown } else { Part::Heart } } else { good };
                    let _ = write!(out, "{p:?} ");
                    fig.press(p);
                    k = (k + 1) % len;
                    if k == 0 {
                        let _ = writeln!(out, "score {}", fig.score);
                    }
                }
            }
            if n == 2900 {
                fig.lie(true);
                fig.dizzy(true);
            }
        })
    }
}

fn mute() {
    let v = if sound::VOLUME.load(Relaxed) == 0 { FULL } else { 0.0 };
    sound::VOLUME.store(v.to_bits(), Relaxed);
}
/// Not the loudest: it stands on a desk.
const FULL: f32 = 0.6;

fn run(out: &mut Serial, mut fig: Figure, mut board: impl FnMut(Ask)) -> ! {
    sound::VOLUME.store(FULL.to_bits(), Relaxed);
    let (mut next, mut last, mut longest, mut n) = (now(), now(), 0, 0u32);
    // the face that is being sent, row by row
    let (mut gen, mut shown, mut row) = (0, Face::default(), usize::MAX);
    let mut dots = [[0; 3]; MOST];
    let (mut old, mut first) = (usize::MAX, true);
    loop {
        let begin = now();
        board(Ask::Step(n, &mut fig, out));
        if let Some(c) = out.key() {
            match c {
                b'c' | b'h' | b'1'..=b'4' => fig.press(match c {
                    b'c' => Part::Crown,
                    b'h' => Part::Heart,
                    b'1' => Part::GloveL,
                    b'2' => Part::GloveR,
                    b'3' => Part::BootL,
                    _ => Part::BootR,
                }),
                b'g' => fig.play(fig.game.state == State::Off),
                b'm' => mute(),
                b'+' | b'-' => {
                    let v = f32::from_bits(sound::VOLUME.load(Relaxed)) + if c == b'+' { 0.1 } else { -0.1 };
                    sound::VOLUME.store(v.clamp(0.0, 1.0).to_bits(), Relaxed);
                }
                b'?' => picture(out, &fig),
                c => board(Ask::Letter(c, out)),
            }
        }
        let d = (begin - last) as f32 / 1e6;
        last = begin;
        let mute = sound::VOLUME.load(Relaxed) == 0;
        fig.tick(d.min(0.1), (!mute).then(sound::heard));
        while let Some(s) = fig.sound() {
            sound::blip(s);
        }
        for (a, v) in sound::VOICES.iter().zip(fig.voices()) {
            a.store(v.to_bits(), Relaxed);
        }
        if fig.gen != old {
            old = fig.gen;
            let _ = writeln!(out, "generation {}: {} x {} dots, {} colours, voices {}", old + 1, GRID[old], GRID[old], face::COLOURS[old], old + 1);
            #[cfg(feature = "bare")]
            picture(out, &fig);
        }
        board(Ask::Light(fig.light()));
        // a new picture when the last one is out and something has changed
        let f = fig.face();
        if row >= GRID[gen] && (first || f != shown || fig.gen != gen) {
            (gen, shown, row, first) = (fig.gen, f, 0, false);
        }
        n = n.wrapping_add(1);
        #[cfg(feature = "bare")]
        if n == 3000 {
            picture(out, &fig);
            let _ = writeln!(out, "loudest {}", sound::PEAK.load(Relaxed));
        }
        longest = longest.max((now() - begin) as u32);
        if n % 2000 == 0 {
            let _ = writeln!(out, "in 20 s: a step took at most {longest} us of {STEP}, 4 ms of sound {} us, dry {}", sound::LONGEST.swap(0, Relaxed), sound::DRY.load(Relaxed));
            longest = 0;
        }
        next += STEP;
        if now() > next + 5 * STEP {
            next = now();
        }
        // until the next step: the face, and the text. A row takes at most 5 ms
        while now() < next {
            if row < GRID[gen] && now() + if gen == 0 { 4_000 } else { 1_500 } < next {
                face::row(gen, &shown, row, &mut dots);
                board(Ask::Row(gen, row, &dots));
                row += 1;
            }
            out.send();
        }
    }
}

/// The face for a computer: how many dots, and their colour.
fn picture(out: &mut Serial, fig: &Figure) {
    let (g, f) = (fig.gen, fig.face());
    let _ = write!(out, "\nFACE {} gx {:?} gy {:?} blink {:?} mouth {:?} mood {:?} :", GRID[g], f.gx, f.gy, f.blink, f.mouth, f.mood);
    let mut dots = [[0; 3]; MOST];
    let (mut c, mut k) = ([0; 3], 0u32);
    for j in 0..GRID[g] {
        face::row(g, &f, j, &mut dots);
        for d in &dots[..GRID[g]] {
            if *d != c && k > 0 {
                let _ = write!(out, " {k:x}.{:02x}{:02x}{:02x}", c[0], c[1], c[2]);
                k = 0;
            }
            c = *d;
            k += 1;
        }
        // the queue is small
        for _ in 0..20_000 {
            out.send();
        }
    }
    let _ = writeln!(out, " {k:x}.{:02x}{:02x}{:02x} END", c[0], c[1], c[2]);
}

#[panic_handler]
fn panic(info: &core::panic::PanicInfo) -> ! {
    // SAFETY: nothing else runs any more.
    let p = unsafe { esp_hal::peripherals::Peripherals::steal() };
    let mut out = Serial::new(p.USB_DEVICE, p.UART0, p.GPIO43);
    loop {
        let _ = writeln!(out, "\n*** PANIC: {info}");
        let t = now();
        while now() - t < 2_000_000 {
            out.send();
        }
    }
}
