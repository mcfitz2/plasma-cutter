# Handoff: moving to Claude Code on the Mac

*Written 24 Dec 2026. This covers the torch height control boards, their CAD models and this repository. The [design doc](design-doc.md) covers the whole machine.*

## Where things stand

Nothing has been built, ordered or wired.

| Piece | State |
| --- | --- |
| Machine CAD | Finished in Fusion: "Fold-away plasma cutter", version 167 |
| FluidNC settings | Written; pass the simulation in CI, never run on the real controller |
| Cutter board, rev G | Schematic and layout finished, checks pass, not ordered |
| THC board, rev F | Same |
| Z interposer, rev E | Same; bare board, all hand-soldered |
| Cutter board box | Modeled in Fusion, not printed |
| Pico and ESP32 firmware | **Not written** |

GitHub checks the boards and the FluidNC settings, and both pass on `main`. See [pcb/README.md](../pcb/README.md) for what the board checks cover.

## What to do next

1. **Order the boards.** First:
   - Look over all three in KiCad.
   - Pick the RJ45 jack, fuse, terminals and headers. They have footprints but no order numbers.
   - Check stock and price of the isolated supply again (H0505S-1WR3, JLCPCB C7500943). It is hand-soldered.
   - Download `factory-files` from the latest Circuit boards run on GitHub. Nobody has opened these files yet, so check the Gerbers in a viewer, and check part rotations in JLCPCB's preview.
2. **Write the firmware.** The Pico reads the arc voltage and sends it at 9600 baud. The ESP32 runs the height control. Pins are in the pcb README and the behavior is in the design doc. [TomTF/thc](https://github.com/TomTF/thc) is the reference project.
3. **Bench test the first cutter board** before soldering the Pico on. `+5V_ISO` should be 4.5 to 5.5 V. Some small parts sit under the Pico and can't be reached afterward.
4. **Print the box** in ASA. Measure the real heat-set inserts first: the model uses a stand-in shape and 4.0 mm holes.

The design doc's open items list the real-world measurements still needed. For these boards the main ones are the pinouts of the cutter's 2-pin and 4-pin ports, and whether the cutter's foot face is flat and clear where the box is taped.

## Decisions already made

Don't reopen these without a reason.

- **FluidNC stays unmodified.** Height control is separate hardware that switches the Z step signals.
- **Arc voltage stays at the cutter.** Only RS-485 data, 5 V, arc OK and torch start travel over the Cat5.
- **6-Pack module socket 5 stays free.** That is why the THC board has its odd shape.
- **Few ribbon cables.** The THC board and interposer share one 9-wire cable.
- **Cutter board layout:** both terminal blocks on the left edge, RJ45 alone on the right.
- **Isolated supply:** H0505S-1WR3 replaced the B0505S-1WR3, whose pins left only 0.94 mm across the barrier.
- **R17, 470 Ω across the isolated 5 V,** is a deliberate load. The supply needs at least 20 mA, and a Pico alone draws only about that.
- **No screen for now.** The THC board keeps an unused display header, J6.
- **No standoff or panel hole** for the THC board's second screw hole, H2.

## Not proven

- The 9600 baud link through the optocoupler. Check its edges with a scope.
- The isolated supply's internal insulation distance. EVISUN's datasheet gives 6,000 V DC but no distance. Mornsun's version of the part states more than 5 mm.
- The voltage scale (about 101 to 1). Calibrate it against a meter.
- The size of the plasma cutter in CAD, which was estimated from photos.
- Clearance between the interposer and the 6-Pack capacitor behind the Z socket. In the model, one solder tail touches it by about 0.4 mm, so trim the tails flush.

## Setting up on the Mac

- **Repository:** `git clone https://github.com/mcfitz2/plasma-cutter`. The old `thc-handoff.zip` is out of date; don't use it.
- **KiCad:** `pcb/kicad_rules.py` needs `kicad-cli` from KiCad 8 or newer. On a Mac it is normally at `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`; add that folder to `PATH`.
- **The other board scripts are Linux-only for now.** `check_boards.py` and `generator/` use KiCad 7's Python module and its libraries in `/usr/share/kicad`. Let GitHub run the checks, or use an Ubuntu 24.04 container. Moving them to a newer KiCad is a reasonable cleanup, but keep the self-tests passing.
- **Saving a board in a newer KiCad converts it,** and KiCad 7 can't open it afterward. That would break `check_boards.py` in CI. Move the checks first.
- **Fusion:** turn on the MCP server under Preferences > General > API, then add it to Claude Code.
- **Design doc:** the working copy is the Claude doc "Fold-away CNC plasma cutter: design doc". `docs/design-doc.md` is a copy of it, so change both.

## CAD files

Board models are on the Mac in `~/Documents/THC boards 3D/`. The current ones are **THC cutter board rev G**, **THC board rev F** and **Z interposer rev E**. Older revisions there can be ignored.

In Fusion:

- **"Fold-away plasma cutter"** holds the whole machine. The cutter board, its box, screws, inserts and tape are in "THC cutter board assembly", inside "Cart assembly".
- **"6-pack FluidNC controller with modules and drivers"** is a separate document, linked into the first. The THC board and Z interposer live there. Edit that document, save it, wait for the upload, then update the link in the main assembly.

Two leftovers were open in Fusion when this was written:

- An extra "6-pack" window (version 2) that shows unsaved changes. Close it **without** saving.
- The main assembly also shows unsaved changes. These are only view changes; version 167 has all the work.

### Exporting a board as STEP

Export with `kicad-cli pcb export step --subst-models --user-origin 100x100mm`. Every board's top left corner is at (100, 100) mm, so the model lands with that corner at the origin. Three parts on the cutter board need a different model first, set on a copy of the board:

| Part | Model |
| --- | --- |
| J2 | `Raspberry Pi Pico R3 - official.step` from the folder above, offset (−1.61, −49.63, 3.04), rotated (−90, 0, 0). Keep the pin header model too |
| J3 | KiCad's `Connector_RJ.3dshapes/RJ45_Amphenol_RJHSE538X` |
| U2 | A plain 19.5 × 9.8 × 12.5 mm box; KiCad has no model for it |

## Fusion scripting: what went wrong before

- `print()` output may not come back. Raising an exception with the data works, but **a script that raises undoes all its changes**. Read and write in separate scripts.
- **Save before opening another version of a file.** Opening an old version and closing it once closed the unsaved working copy too.
- A script that times out has often finished. Check before running it again.
- The API works in centimeters.
- To place copies of a part, add them with an explicit position. Copying an existing part's transform put them in the wrong place, and moving parts afterward added a new timeline warning.
- Eight older timeline warnings are normal in the main assembly: Planar 5, Position2, 3, 5, 8, 9 and 10, and "X limit switch 4.5 mm left".
- After any change, compare the rest of the assembly's positions with what they were before.

## Working with the board files

- `generator/boards.py` is the source for the schematics, connection lists and parts lists. If you edit a schematic in KiCad, change the script to match, or CI fails.
- Running `boards.py` resets the project files and their design rules. That is how the interposer once lost its rules. Lay out every board again afterward, or restore the `.kicad_pro` files from git.
- Routing is automatic except the arc divider and the measuring line, and can differ from run to run. Always rerun the checks.
- The part overlaps in `ALLOWED_OVERLAPS` are intentional.
- Silkscreen warnings were never cleaned up.

## Loose end

The `pcb-files` branch on GitHub matches the first version of the boards on `main` and can be deleted.
