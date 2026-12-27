# The shape

The figure as numbers. Everything else is made from this folder.

| [data](data) | |
|---|---|
| `figure.json` | Everything in one file, in mm: 76 plates flat and standing, folds with angle and width of the bend, edges with rivets and tabs, links, wires, golden areas, skeleton, ears, floor, order of the folds. An edge with `id` n has the number n + 1 on the board |
| `mesh.dxf` | The skin, seen from its printed side, one layer for each thing. What is on the inside is not mirrored |
| `bone.dxf`, `floor.dxf` | Skeleton with ears, and the floor |
| `fold-order.csv`, `seams.csv` | What to fold when, and which edge closes after which fold. Plus is a fold away from you, minus towards you |
| `paper-pattern.pdf` | The skin as a paper model, on A3 and on two sheets of A4 |
| `body.obj` | The closed body, for a 3D program |
| `pins.json` | Which wire is on which pin, written by `../hardware/tools/design.py` |
| `test_vectors.json` | Faces, voices, links and a game of the first draft in JavaScript. The program in Rust has to give the same answers |

| [checks](checks) | needs only `data`, NumPy, Shapely, ezdxf |
|---|---|
| `check_geometry.py` | Is the body closed, does the sheet fold to it, does nothing overlap, are gold and holes outside the bends, is the tongue cut free |
| `check_line.py` | Does the wire read the right links, for each edge alone and for 2,000 random mixes |
| `check_inside.py` | Do skeleton, parts and display fit, are the cables long enough |

| [tools](tools) | |
|---|---|
| `body.py` | The figure: right half and middle written down, the left half is its mirror |
| `unfold.py` | Looks for a way to cut it open into one piece, the same left and right |
| `design.py`, `art.py`, `wires.py` | Tabs, rivets, window, print and gold, the wires on the inside |
| `bone.py`, `bonetex.py`, `parts3d.py` | Skeleton, floor, ears and the things inside |
| `order.py`, `fold.py`, `openings.py` | An order of folds without a collision, found backwards: it opens the closed figure plate by plate. How large the holes in the soles must be |
| `export_data.py`, `paper.py` | Write `data` |

The letters are my 6 x 6 font (`tools/haruka_apps_6x6.bdf`, MIT).
