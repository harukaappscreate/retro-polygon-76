# Face, tune, game and senses

| Folder | |
|---|---|
| `figure` | Rust, `no_std`. What the figure thinks. It knows neither the ESP32-S3 nor the browser. `face.rs`: the face in four generations. `tune.rs`: four voices, made while they play. `senses.rs`: the links, the gold, up and down. `lib.rs`: moods, eyes, the game |
| `web`, `page` | The page. `web` is the program above as WebAssembly. `page/body.js` folds the sheet, `page/app.js` shows it in 3D with [three.js](https://threejs.org) |

`build.sh` runs the tests, `build.sh web` also makes `../docs/index.html`, one file with everything in it. It needs Rust, and for the page a nightly Rust with its source, Node, Python 3 with OpenCV, and `gerbv`.

| Test | |
|---|---|
| `figure/tests/spec.rs` | 28 faces, four voices, 24 readings of the links and a game against the first draft (`../shape/data/test_vectors.json`). The gold with noise and a warm room. Tipping over. A whole day of the figure, from the first links to falling asleep |
| `page/test_page.py` | Uses the finished page like a person, in the size of a computer and of a phone |

What you see on the boards of the 3D figure are the Gerber files: `page/make_textures.py`. `page/make_model.py` collects the shape from `../shape` and `../hardware` into `model.json`, `page/make_font.py` turns my dot letters into a font.
The page draws like the consoles: few large dots and a small palette first, a smooth picture at the end.

`page/pictures` has the scripts for the pictures of the README: `figure.py` (Blender), `gifs.py` (films the page with a clock that goes step by step), `flat.py` (the flat boards), `figures.py` (drawings).
