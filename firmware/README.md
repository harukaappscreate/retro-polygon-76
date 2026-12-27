# Firmware of RETRO POLYGON 76

For the ESP32-S3-WROOM-1 N16R8. Rust with esp-hal, no operating system.

**The boards have not been manufactured, so this firmware has never run on them.**

| | |
|---|---|
| Face, tune, game, senses (`../software/figure`) | 8 tests pass. 28 faces are the same as in the first program, dot by dot; the four voices are at most 1 of 32,767 apart |
| The pins in `src/`, against the finished board (`tools/check_pins.py`) | 23 of 23 |
| Espressif's QEMU (`tools/run_qemu.py`) | It starts, its edges close, the face goes from 8 x 8 to 64 x 64, it plays its game with itself. 5 faces are the same as on the computer, dot by dot |
| Real display, touch, reader of the edges, tilt, amplifier | **not tested**. Written from the data sheets |

This is an unofficial project, not affiliated with Espressif. No warranty.

## Put it on the board

`dist/retro-polygon-76.bin` goes to address `0x0`:

    esptool --chip esp32s3 write-flash 0x0 retro-polygon-76.bin

Do it before you fold: stand the bare skeleton in the slots of the floor and tack four joints underneath, 5 V, GND and the two of USB. You need them again at the end, so use little solder. If the computer does not see the board, hold BOOT, press EN, let go of BOOT, and try again. Both buttons are on the floor, and need the two joints beside USB.

## What it tells and hears

On the USB port and on GPIO 43 (only out, 115200 baud): whether both chips answered, which of the 15 links are closed, what was touched, and every 20 seconds how long a step took at most.

These letters work on the USB port, so you can try it before the gold works:

| | |
|---|---|
| `c` `h` `1` `2` `3` `4` | touch the head, the heart, the left and right hand, the left and right foot (as you look at it) |
| `g` | the game, on or off |
| `m` `+` `-` | sound on or off, louder, softer |
| `e` | the 15 links, 1 = closed |
| `t` | the numbers of the ten touch pins. They must grow under a finger |
| `r` | turns the picture. If the face stands on its head, write `true` behind `TURNED` in `src/main.rs` |
| `?` | sends the face as text |

## How it works

- **Core 0** takes a step every 10 ms: one question to the line along the edges, every 20 ms the gold, every 50 ms gravity. Then the figure thinks. In the time that is left it draws the face and sends it, one row of the grid after the other.
- **Core 1** makes the sound, 4 ms at a time, 32 kHz, and has nothing else to do.
- **The edges:** 16 taps sit on one line that runs through 72 edges. The reader pulls one tap down and looks if the next one follows. All 15 links take 0.15 seconds, and three rounds must agree.
- **The gold:** esp-hal has no touch driver for this chip, so `src/touch.rs` sets the registers itself, in the order of ESP-IDF. What a touch is, is decided in `../software/figure/src/senses.rs`: 6 % more than at rest, and only the area that changed most.
- **Up** is the way that was up when the power came on. So it does not matter how the sensor sits.
- After three minutes without a touch the figure falls asleep: dark and silent. A finger wakes it.

## Build

Needs Rust with the `esp` toolchain ([espup](https://github.com/esp-rs/espup)) and `espflash`.

    ./build.sh               # tests, then dist/retro-polygon-76.bin
    BARE=out.bin ./build.sh  # also one for qemu-system-xtensa -M esp32s3

## License

MIT (c) 2026 haruka_apps. The image in `dist/` contains software by others:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and `licenses/`.
