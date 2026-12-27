//! The gold on the skin, through the touch pins of the ESP32-S3. esp-hal has no
//! driver for them on this chip. The registers are set in the order of ESP-IDF
//! v5.4 (components/hal/esp32s3, touch_hal_init and touch_hal_config), with its
//! usual numbers. The pins measure one after the other, all by themselves.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use esp_hal::peripherals::{self as p, LPWR, RTC_IO, SENS};
use polygon_figure::senses::GOLD;

pub struct Touch {
    /// Touch channel n is GPIO n. In the order of `GOLD`.
    pins: [usize; GOLD.len()],
}
impl Touch {
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        _: p::GPIO10<'static>, // TOUCH_crown
        _: p::GPIO7<'static>,  // TOUCH_crown_2
        _: p::GPIO9<'static>,  // TOUCH_crown_3
        _: p::GPIO13<'static>, // TOUCH_heart
        _: p::GPIO8<'static>,  // TOUCH_glove_L
        _: p::GPIO6<'static>,  // TOUCH_glove_R
        _: p::GPIO12<'static>, // TOUCH_boot_L
        _: p::GPIO11<'static>, // TOUCH_boot_L_2
        _: p::GPIO4<'static>,  // TOUCH_boot_R
        _: p::GPIO5<'static>,  // TOUCH_boot_R_2
    ) -> Self {
        let pins = [10, 7, 9, 13, 8, 6, 12, 11, 4, 5];
        let (r, s, io) = (LPWR::regs(), SENS::regs(), RTC_IO::regs());
        let done = || {
            r.touch_ctrl2().modify(|_, w| unsafe { w.touch_timer_force_done().bits(3) });
            r.touch_ctrl2().modify(|_, w| unsafe { w.touch_timer_force_done().bits(0) });
        };
        // stop, and no pin yet
        r.touch_ctrl2().modify(|_, w| w.touch_start_en().clear_bit().touch_slp_timer_en().clear_bit());
        done();
        s.sar_touch_conf().modify(|_, w| unsafe { w.sar_touch_outen().bits(0) });
        r.touch_scan_ctrl().modify(|_, w| unsafe { w.touch_scan_pad_map().bits(0) });
        s.sar_touch_conf().modify(|_, w| w.sar_touch_status_clr().set_bit());
        // 500 times up and down for a measurement, 15 ticks of the slow clock between two rounds, from 0.5 to 2.2 V
        r.touch_ctrl1().modify(|_, w| unsafe { w.touch_meas_num().bits(500).touch_sleep_cycles().bits(15) });
        r.touch_ctrl2().modify(|_, w| unsafe { w.touch_xpd_wait().bits(0xFF).touch_dbias().set_bit().touch_drefh().bits(3).touch_drefl().bits(0).touch_drange().bits(2) });
        r.touch_scan_ctrl().modify(|_, w| w.touch_inactive_connection().set_bit()); // who waits is GND
        r.touch_ctrl2().modify(|_, w| w.touch_clkgate_en().set_bit());
        s.sar_touch_chn_st().write(|w| unsafe { w.sar_touch_channel_clr().bits(0x7FFF) });
        r.touch_approach().modify(|_, w| w.touch_slp_channel_clr().set_bit());
        s.sar_peri_clk_gate_conf().modify(|_, w| w.iomux_clk_en().set_bit());
        let mut mask = 0u16;
        for n in pins {
            io.touch_pad(n).modify(|_, w| unsafe { w.mux_sel().set_bit().fun_sel().bits(0).fun_ie().clear_bit().rue().clear_bit().rde().clear_bit().tie_opt().clear_bit() });
            s.sar_touch_thres(n - 1).modify(|_, w| unsafe { w.bits(0x1F_FFFF) }); // the chip itself does not decide, `Skin` does
            mask |= 1 << n;
        }
        // fastest current, 7, for all: 3 bits for each pin, pin 0 at the top; pins 10 to 14 in the second register
        r.touch_dac().modify(|_, w| unsafe { w.touch_pad4_dac().bits(7).touch_pad5_dac().bits(7).touch_pad6_dac().bits(7).touch_pad7_dac().bits(7).touch_pad8_dac().bits(7).touch_pad9_dac().bits(7) });
        r.touch_dac1().modify(|_, w| unsafe { w.touch_pad10_dac().bits(7).touch_pad11_dac().bits(7).touch_pad12_dac().bits(7).touch_pad13_dac().bits(7) });
        r.touch_scan_ctrl().modify(|_, w| unsafe { w.touch_scan_pad_map().bits(mask) });
        s.sar_touch_conf().modify(|_, w| unsafe { w.sar_touch_outen().bits(mask) });
        // go: a timer begins each round
        r.touch_ctrl2().modify(|_, w| w.touch_start_force().clear_bit());
        done();
        r.touch_ctrl2().modify(|_, w| w.touch_slp_timer_en().set_bit());
        Touch { pins }
    }
    /// The last measurement of each. More = a finger.
    pub fn read(&self) -> [u32; GOLD.len()] {
        let s = SENS::regs();
        s.sar_touch_conf().modify(|_, w| unsafe { w.sar_touch_data_sel().bits(0) }); // raw
        self.pins.map(|n| s.sar_touch_status(n - 1).read().data().bits())
    }
}
