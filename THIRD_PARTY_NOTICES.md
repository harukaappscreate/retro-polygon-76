# Third-party notices

## Hardware

- Most footprints and some symbols come from the KiCad libraries (CC-BY-SA 4.0 with the KiCad library exception,
  https://www.kicad.org/libraries/license/). `hardware/lib` holds copies of them. Some are changed (silkscreen, 3D shapes).
- The upright connector (Molex), the tilt sensor (Bosch) and their 3D shapes in `hardware/lib` were drawn from the numbers in the makers' drawings. Rivets, tabs, golden areas, tongue, feet and slots are my own.

## Firmware

- See [firmware/THIRD_PARTY_NOTICES.md](firmware/THIRD_PARTY_NOTICES.md) and `firmware/licenses/`.

## The page in the browser (`docs/`)

- [three.js](https://threejs.org) 0.188.0, MIT License, Copyright (c) 2010-2026 three.js authors: `software/page/licenses/LICENSE-three.txt`
- [libm](https://github.com/rust-lang/compiler-builtins) for Rust, MIT License, in the program that draws the face: `software/page/licenses/LICENSE-libm.txt`
- It loads nothing from other places.

## By haruka_apps (MIT, as this repository)

- the 6 x 6 letters on the boards and on the page (`shape/tools/haruka_apps_6x6.bdf`, https://github.com/harukaappscreate/haruka-apps-font)
- the circuits around the ESP32-S3, for USB-C and for the amplifier, and the frame of the firmware, from my earlier boards for this jam

The names ESP32-S3, TCA9555, BMA456, MAX98357A and others belong to their owners. They are used here only to say what is meant.
