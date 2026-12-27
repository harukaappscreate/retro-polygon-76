# tools

The scripts that made the two boards. They were written for KiCad 7.0.11 on Linux (`pcbnew`, `kicad-cli`), with NumPy, Shapely, ezdxf and a C++ compiler, and run in this folder.
`make_all.sh` makes everything in `../` again. Comments are partly in Japanese. The shapes come from [`../../shape/data`](../../shape/data).

**The rigid panel** (`retro-polygon-76-bones`: skeleton, floor, ears)

1. `layout.py`: where the four pieces lie on the panel, bridges, breaking holes, slots.
2. `design.py`: every part, what it is wired to, and where it is. The rest is made from this file. It also writes `../../shape/data/pins.json`, which the firmware is compared with.
3. `place.py` looks for overlaps. `snug.py` pushes the small parts close to their chips; `places.json` is its result.
4. `route_prep.py`, `route.cpp`: the router (`run_route.sh bone`, `run_route.sh floor`). The `route_*` files are its result.
5. `make_bones.py` puts it all into the board, with chessboard, bones and words.

**The flexible skin** (`retro-polygon-76-skin`)

6. `design_skin.py`: a board without parts. Each of the 72 edges on the wire is a "part" with two rivets and a bridge. So the schematic shows the wire, and the design rule check knows that an edge is open as delivered.
7. `make_skin.py`: plates of copper that stay out of the bends, gold, wires, print, the numbers of edges and folds.

**Both**

8. `make_3d.py`, `make_lib.py`: the library `../lib` with a copy of every symbol and footprint, so that it looks the same in each version of KiCad.
9. `check.py`: does every pin exist, is every net used twice? `make_sch.py`: the schematics (`run_sch.sh`). `netcmp.py` compares their netlists with the design.
10. `pcb.py`: what both boards need. `fill.py` fills the areas and runs KiCad's design rule check. `stackup.py`: layers and colours.
11. `fab.py`: Gerber and drill files, parts list with shops (`sources.csv`), positions.
12. `check_boards.py` reads the finished boards again and compares them with the plan: outline, rivets, bends, the wire along the edges, tongue and connector, feet and slots, pins.

`from_my_earlier_boards/` holds the footprint of the ESP32-S3 module from [retro-giant-68k](https://github.com/harukaappscreate/retro-giant-68k). It starts from KiCad's library.
