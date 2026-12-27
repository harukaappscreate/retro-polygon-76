# RETRO POLYGON 76 (rev 0.1)

**A flat circuit board folds into a low-poly hero. Every edge that you close with solder makes its face and its music finer.**

![A flat board folds into a figure. Its picture begins with very large dots and gets finer with every step](images/fold.gif)

The skin of this figure is one flexible circuit board. 75 folds and 157 drops of solder make a closed body out of it, without a frame.
And the board knows how far you are. Flat, it has a face of 8 x 8 dots and a tune for one voice. When the last edge is closed, it has 64 x 64 dots and four voices.

### ▶ [Fold it in the browser](https://harukaappscreate.github.io/retro-polygon-76/)

[![Touched, the figure looks at the place. Tipped over, its eyes turn into crosses](images/play.gif)](https://harukaappscreate.github.io/retro-polygon-76/)

Touch its gold, play "copy me" with it, tip it over, look inside. **Face, tune and game on the page are the program that goes on the board.**

*All pictures are 3D drawings, not photos. What you see on the boards comes from the files for the factory.*

An entry for **Retro Board Jam 2026** (fabPlane) by haruka_apps.

> **This is an unofficial project by one person, not affiliated with fabPlane or any maker of parts.**
> **Nothing of it has been manufactured or tested yet, and nobody has folded it.** Use at your own risk. No warranty.

![The finished figure on its chessboard: white and black, with golden crown, gloves, boots and heart](images/hero.jpg)

## An edge is a switch

![Left: two holes on one plate, a golden bridge on the tab of the next, two drops of solder. Right: the wire of the whole board in 15 links](images/line.png)

On the back of the sheet, one wire runs all along the outside. At 72 of the 79 edges it is cut on purpose. Close the edge, and the solder that holds the body together also holds the wire together.

![The same folding, seen through: the skeleton comes in from behind, and the wire turns gold link by link](images/inside.gif)

16 taps divide the wire into **15 links**. A chip pulls one tap low and looks if the next one follows. If it does, all edges between them are closed.
So the board counts 15 links, not 79 edges. The "79" on the page is calculated. Seven edges are so short that they have only one rivet. They hold, but do not count.

## Four generations of one face

![One face with 8, 16, 32 and 64 dots in a row](images/faces.png)

| Links closed | Face | Colours | Voices | You are at |
|---|---|---|---|---|
| 0 to 2 | 8 x 8 | 2 | 1 | the first folds, hands, back of the head |
| 3 to 5 | 16 x 16 | 4 | 2 | legs and boots are closed |
| 6 to 14 | 32 x 32 | 16 | 3 | arms, sides, head |
| 15 | 64 x 64 | 256 | 4 | the last fold, the back |

The tune is 15 seconds long, was written for this figure, and is calculated while it plays.

![Half folded: the head is open, the arms are done, the skeleton shows behind the face](images/half.jpg)

## Playing

![Close to the smiling face, the rivets and the golden gloves](images/heart.jpg)

| | |
|---|---|
| **Plug in USB-C** | It wakes up as 8 x 8 and climbs one generation every 0.8 seconds, as far as its edges are closed |
| **Touch the gold** | It looks there and makes a sound. On head and heart it smiles. The gold is the plating of the board itself |
| **Hold the head for 2 seconds** | "Copy me": it looks at parts of its body, you touch the same ones. Each round has one more |
| **Tip it over** | Crosses for eyes, and the music gets soft. Help it up, and it is happy |
| **Hold head and heart for 2 seconds** | Sound on or off |
| **Leave it alone for 3 minutes** | It falls asleep, dark and silent. A finger wakes it |

Easy on the eyes: nothing flashes. One resistor holds the light of the display at about 10 mA, whatever the program does. It could take 100.

## The boards

| Skin, printed side | Skin, inside |
|---|---|
| ![The flat skin: white film, black print, golden plates](images/skin_front.jpg) | ![The other side: thin wires, numbers for the edges and the order of the folds](images/skin_back.jpg) |

**The skin** is a flexible board of 191 x 360 mm, 2 layers, 0.15 mm thick. White film, black print, gold (ENIG). No parts. 64 cm² of it are gold.
The numbers inside tell what to do: `F1`, `F2`, `V3` ... are the folds in their order (F away from you, V towards you), and an edge has the same number on its tab and beside its rivets.
Copper that is connected to nothing keeps the plates stiff. In the bends there is only wire, across the fold.
The cable is part of the skin too: a tongue, cut out of the window of the face. It goes in through the window and into a connector.

| Skeleton, floor and ears | The other side |
|---|---|
| ![The rigid panel: a printed skeleton, a chessboard, two golden ears](images/bones_front.jpg) | ![Its back: pads for speaker and power](images/bones_back.jpg) |

**The skeleton** is one rigid panel of 134 x 230.6 mm, 4 layers, 1.6 mm, black. It breaks into skeleton, floor and two ears. The feet of the skeleton go through the soles of the boots and through the chessboard, and are soldered underneath. They carry the figure, the power, and USB.

![The skeleton without its skin: display in the head, printed bones, the ears](images/bones.jpg)

| Part | What it does |
|---|---|
| Espressif ESP32-S3-WROOM-1-N16R8 | Thinks, draws, plays, feels ten golden areas. Its radio stays off |
| Newhaven NHD-1.5-240240AF-CSXP | Display, 240 x 240 dots |
| 2 x Molex 0525592852 | Upright connectors: one for the skin, one for the display |
| TI TCA9555 | Reads the wire along the edges |
| Bosch BMA456 | Which way is down |
| Analog Devices MAX98357A, Same Sky CMS-28528N-L152 | Sound. It comes out of 25 holes in the back |

All with a shop and a link in the [parts list](hardware/manufacturing/retro-polygon-76-bones_bom.csv), looked up on 2026-12-27 and 28. The parts of one figure cost roughly 45 US dollars. Boards, assembly and shipping are not in it.

![From behind: the name on the back of the head, the holes for the sound](images/back.jpg)

## Try it with paper first

[**`paper-pattern.pdf`**](shape/data/paper-pattern.pdf) is the same sheet in full size: page 1 for A3, pages 2 and 3 for two sheets of A4 or Letter. Print it at 100 %, cut, fold in the order of the numbers, and glue the tabs. (I have not tried it either. If you do, tell me.)

## Building one

Nobody has built it yet, so take this as the plan.

1. **Ask a factory first.** The skin is an unusual board. Send them the files and these questions: can you do white film on both sides with black print? Can the end of the tongue be 0.30 mm thick, with a stiffener on the printed side? What does it cost?
   [JLCPCB](https://jlcpcb.com/capabilities/flex-pcb-capabilities) recommends yellow film for flexible boards. White is thicker there, and may crack where it bends. That would hurt the look, not the wires.
2. **Order the skin.** `hardware/manufacturing/retro-polygon-76-skin_gerbers.zip`: flexible, 2 layers, 25 µm polyimide, 12 µm copper, white film on both sides, black print on both sides, ENIG. Write into the notes: *"Polyimide stiffener on the TOP side at the end of the tongue, see the STIFFENER file. Total thickness there 0.30 mm +- 0.03, for a Molex 0525592852 connector. The board is folded once, by hand, with an inner radius of 1.5 mm. Please deliver it flat."*
3. **Order the panel** with assembly on the front. `..._bones_gerbers.zip`: 4 layers, 134 x 230.6 mm, 1.6 mm, matte black, white print, ENIG. Parts are in `..._bones_bom.csv`, their places in `..._bones_positions.csv`. `WayWayWay` is printed on the back: PCBWay puts the order number there if you choose "Specify a location".
4. **Break skeleton, floor and ears out** and file the edges. Wipe the dust away with a wet cloth, do not breathe it.
5. **Test everything before you fold.** Speaker on the back, two wires. Display into its connector, contacts up. Stand the skeleton in the slots of the floor and tack four joints: 5 V, GND, and the two of USB. Write [the firmware](firmware). A face of 8 x 8 should appear. Then take the floor off again.
6. **The face.** A frame of black foam, 3.95 mm thick, goes between the plate of the face and the display. The tongue goes through the window, over the display, and into the upper connector, its contacts up.
7. **Fold along the numbers,** over a rod of 3 mm. A tab goes *under* the plate with the same number. Hold it with paper tape, then one drop of solder into each rivet, 1 to 2 seconds. The solder must reach the gold on the tab. [seams.csv](shape/data/seams.csv) tells after which fold an edge is closed. **Pull the plug while you solder.**
8. The figure tells you how it goes: after fold 25 it should be at 16 x 16, after fold 39 at 32 x 32. If not, send it an `e` over USB: it lists the 15 links.
9. **The back comes last.** With fold 45 and nine rivets the body is closed, and the face has 64 x 64 dots.
10. **Ears** into the two slots of the crown, a little solder at their roots. **Feet** through the slots of the floor, eight joints underneath. Four rubber feet of 2.5 mm or more under the floor.

After that it cannot be taken apart again. So check display, sound, touch and all links before step 10.

## What has been checked, and what has not

| | |
|---|---|
| Both schematics and both boards in KiCad 10.0.9 ([reports](hardware/checks)) | 0 errors, 0 warnings, 0 unconnected |
| [The finished board files](hardware/tools/check_boards.py) against the plan | Outline and openings at most 0.0005 mm off, 157 rivets in place. No copper plate, gold or hole in a bend. The tongue meets the connector, contact by contact |
| The wire along the edges, from the nets of the board | All 72 closed: 15 links. One left open: the right link is missing and no other, 72 times |
| [The shape](shape/checks): does it close, does it unfold | 76 plates land in their place, 0.02 mm off at most. No two plates overlap on the sheet |
| Folding with the skeleton inside, 45 movements | No plate runs into another one, into the skeleton, or into the display. Paper tape and the two cables are not in this calculation |
| [Skeleton, parts, display, cables](shape/checks/check_inside.py) in the closed body | They fit. The tongue needs 25.4 mm and has 27.5 |
| Face, tune, game, senses ([tests](software/figure/tests/spec.rs)) | 28 faces and the four voices are the same as in the first draft, written in another language |
| Firmware in Espressif's QEMU, without the board | It starts, goes through all generations, plays its game. Five faces are the same as on the computer, dot by dot |
| The page, in Chrome, on a computer and in the size of a phone | Folding, touching, game, tipping over, looking inside. No errors |
| **The skin, the skeleton, the figure** | **not made, not tested** |
| **Whether two hands can fold it and reach 157 rivets** | **my largest worry.** The film springs back, paper does not |
| **Whether white film and print crack in the bends** | not known. 3.6 cm² of print lie in bends |
| **Whether bare gold feels a finger well** | a guess. The middle of the crown is the hardest: 13 wires run behind it |
| **How loud, how bright, how stiff, and what the skin costs** | only estimated, or not asked |

## Is it new?

The idea started with my own [vrm-retro-papercraft](https://github.com/harukaappscreate/vrm-retro-papercraft), which turns 3D characters into paper models. The figure, its net and its tabs are new.

Others have folded circuit boards before. [PCB Papercraft](https://hackaday.io/project/174910-pcb-papercraft) by Stephen Hawes is a low-poly face of rigid boards, with eyes that light up. [PCBend](https://mfremer.github.io/publications/pcbend) bends rigid boards around a printed core, a cat among them.
The [Origami Butterfly](https://lindzey.github.io/blog/2019/11/26/origami-butterfly/) by Laura Lindzey is a white flexible board, folded and held by solder. She also tells where it cracked. All Flex showed a [folded dog](https://iconnect007.com/article/104228/all-about-flex-origami-interconnection/104231/pcb), and there are [origami robots](https://dl.acm.org/doi/abs/10.1145/3267305.3267620) and a [foldable rover](https://hackaday.com/2023/03/30/foldable-pcb-becomes-tiny-rover/).

When I searched on 2026-12-27 and 28, I found no folded board that measures how far it is folded, and none that changes with it. I may have missed one.

**From my own earlier work:** the circuits around the ESP32-S3, USB-C and the amplifier, and the frame of the firmware, come from my earlier boards for this jam. The letters on the boards are my 6 x 6 font. This is a separate entry from those.

## Files

| Folder | |
|---|---|
| [hardware](hardware) | Two KiCad projects (made with KiCad 7, checked with KiCad 10): `...-skin` and `...-bones`, their schematics as PDF ([skin](hardware/retro-polygon-76-skin-schematic.pdf), [bones](hardware/retro-polygon-76-bones-schematic.pdf)), `manufacturing/`, [checks](hardware/checks), and the [scripts](hardware/tools) that made them |
| [shape](shape) | The figure: its mesh, its net as DXF, the order of the folds, the paper pattern, and the programs that calculated them |
| [software](software) | Face, tune, game and senses in Rust, and the page |
| [firmware](firmware) | For the ESP32-S3. A ready image is in `dist/` |
| [docs](docs) | The page, finished |

## How AI was used

Two AI assistants worked on this. The idea started with my paper models. I chose it among others, chose the name and the colours, and ran the checks in KiCad 10 on my computer.

- **An AI chat** worked out the figure with me: the mesh, the net, the order of the folds, the wire along the edges, the tune, and a first page in JavaScript.
- **Claude** (Anthropic) made the boards: the scripts that make schematics, boards and Gerber files, a router for the wires, the program in Rust, the firmware, the page, the pictures and the tests.

What we learned:

- Look at the finished thing, not only at the reports. All checks were green while the tongue was still attached at both ends: a rule for round corners had closed a gap of 0.8 mm. A picture showed it. Now a check cuts the root of the tongue and looks if it falls out.
- Drawings of the makers win against assumptions. The cable of the display is wider and leaves at another place than planned, so the display moved 1.75 mm to the back and 1.6 mm down.
- A game console generation is a good unit for progress. Nobody reads "11 of 15", but everybody sees that a face got finer.

## License

MIT (c) 2026 haruka_apps. Parts by others: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The names of parts and companies belong to their owners. They are used here only to say what is meant.
