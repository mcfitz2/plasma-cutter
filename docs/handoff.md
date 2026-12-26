# Handoff: moving to Claude Code on the Mac

*Written 24 Dec 2026. Two sessions wrote this: one designed the machine, its wiring plan and the FluidNC settings, the other the torch height control boards. The [design doc](design-doc.md) has the full design and parts lists.*

## Where things stand

Nothing has been built, ordered or wired.

| Piece | State |
| --- | --- |
| Machine CAD | Finished in Fusion: "Fold-away plasma cutter", version 168 |
| Machine design check | Passed for full travel, folding, plates, screws and tipping, before the cutter board and its box were added |
| Laser-cut and print files | **Not exported**, except one DXF (see [CAD files](#cad-files)) |
| FluidNC settings | Written; pass the simulation in CI, never run on the real controller |
| Cutter board, rev G | Schematic and layout finished, checks pass, not ordered |
| THC board, rev F | Same |
| Z interposer, rev F | Same; bare board, all hand-soldered. Rev F adds J7, a tap for the bench test |
| Fake cutter board, rev A | Bench fixture that stands in for the plasma cutter. Schematic and layout finished, checks pass, not ordered. Its firmware starts on an emulated chip; the laptop test script has only been run against that |
| Cutter board box | Modeled in Fusion, not printed |
| Pico firmware | Written in Rust; passes on an emulated chip, never run on a real one. See [thc-firmware/README.md](../thc-firmware/README.md) |
| ESP32 firmware | Written in Rust; the height control passes on a simulated machine and the program starts on an emulated chip. Never run on a real one. The Wi-Fi setup page is not written; settings go over USB |

GitHub checks the boards and the FluidNC settings, and both pass on `main`. See [pcb/README.md](../pcb/README.md) for what the board checks cover.

## What to do next: the machine

Most of this waits on measuring real parts. Don't cut, print or order the affected parts before then.

1. **Measure what is on hand:**

   | Measure | It decides |
   | --- | --- |
   | HGR20 rail hole pitch and end offset, HGH20CA block holes | X carriage plate and rail screws |
   | NEMA 23 motors: shaft size, body length, rated current, step angle | Pulleys (1/4 in bore assumed), drivers, steps per mm |
   | Hand torch: round section, its height, handle end to nozzle tip | Torch ring and spatter shield |
   | Cable chains: outside size, link pitch, bend radius, end holes | Chain shelves and brackets |
   | Plasma cutter outside size; may it stand on its back end? | Cutter tray, footprint, cutter board box |
   | Enclosure flange holes | Printed feet |

2. **Read the labels:** power supply voltage and its 115/230 V switch, 6-Pack board version (28 V limit before version 1.5), stepper driver type.
3. **Check the cutter's CNC port with a meter** before connecting anything. Pins 1 and 2 should need only a contact closure.
4. **Export the files to order and print** once the sizes are confirmed. The laser-cut parts are planned for SendCutSend. Uploading, accepting terms and paying are the user's steps.
5. **Build a pen-plotter version first,** then fit the torch. The acceptance tests are in the design doc.
6. **Bring up the controller** with the checklist in [firmware/README.md](../firmware/README.md), with the torch cable unplugged.

## What to do next: the height control boards

1. **Order the boards.** First:
   - Look over all four in KiCad.
   - Check stock again. Every part now has an order number; the hand-soldered ones are listed in [pcb/README.md](../pcb/README.md#parts-to-solder-by-hand).
   - Download `factory-files` from the latest Circuit boards run on GitHub. Nobody has opened these files yet, so check the Gerbers in a viewer, and check part rotations in JLCPCB's preview.
2. **Check the ESP32 dev board:** `espflash board-info` must show chip revision 3.0 or newer. Then load the firmware and go through the checks in [thc-firmware/README.md](../thc-firmware/README.md#settings).
3. **Bench test the first cutter board** before soldering the Pico on. `+5V_ISO` should be 4.5 to 5.5 V. Some small parts sit under the Pico and can't be reached afterward.
4. **Bench test the whole chain with the fake cutter** before connecting the plasma cutter: [wiring](../pcb/README.md#bench-testing-the-whole-chain-with-the-fake-cutter), then the [laptop test](../thc-firmware/README.md#the-fake-cutter). It needs a second ESP32 dev board.
5. **Print the box** in ASA. Measure the real heat-set inserts first: the model uses a stand-in shape and 4.0 mm holes.

The design doc's open items list the real-world measurements still needed. For these boards the main ones are the pinouts of the cutter's 2-pin and 4-pin ports, and whether the cutter's foot face is flat and clear where the box is taped.

## Decisions already made

Don't reopen these without a reason.

The machine:

- **Rigid Y arm; the whole table folds.** An earlier folding arm was dropped because play in its hinge grew about 13 times at the torch.
- **Hand torch, open slats, no water table.** The torch holder, ring and shield stay as drawn until the real torch is measured.
- **Floating head with a probe switch.** No ohmic sensing: the stock torch has no isolated shield cap.
- **No X travel lock, no laser crosshair, no outrigger.** The spatter shield protects the torch head; the cutter needs no spark shield of its own.
- **Nothing may stick out past the machine's footprint,** and the folded machine must go under the CNC router's cart. The opening is about 42 in tall × 36 in wide × 36 in deep (the user's figures from memory, if anything bigger; don't ask again). The folded machine is 42.4 in long, so about 6.4 in sticks out of the cart. The user accepted that.
- **Rails mount with T-nuts,** not tapped holes in the extrusion.
- **Cable holders and small brackets are printed,** not bought.
- **Wiring in CAD is only for planning space.** Don't model every wire.

The boards and controller:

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

The machine:

- Every size in the measuring table above.
- FluidNC on the real 6-Pack: driver type, microstepping, motor directions, switch wiring, and that the torch relay stays off while the board starts.
- Usable Y travel. The settings allow 590 mm (23.2 in), a little under the 24 in goal, to stay clear of the switch and the stop.
- Stability. The design doc’s tipping figures were recalculated on 24 Dec 2026 with the cutter outside the left legs, from estimated weights. The worst is 12° backward with the table open. Every part in the Fusion model is set to steel, so don’t use Fusion’s own weights.
- The T-slot cable tie holders. Print one and try it; the clip thickness is the parameter `tslot_clip_t`.

The boards:

- The 9600 baud link through the optocoupler. Check its edges with a scope.
- The isolated supply's internal insulation distance. EVISUN's datasheet gives 6,000 V DC but no distance. Mornsun's version of the part states more than 5 mm.
- The Pico's converter near 152 V, where the chip has a known flaw. See the [firmware README](../thc-firmware/README.md).
- The voltage scale (about 123 to 1). Calibrate it against a meter.
- The size of the plasma cutter in CAD, which was estimated from photos.
- Clearance between the interposer and the 6-Pack capacitor behind the Z socket. In the model, one solder tail touches it by about 0.4 mm, so trim the tails flush.
- Clearance around the interposer's J7 header, added in rev F at the left edge beside the Z driver socket. It is not in the Fusion model or the STEP files, which still show rev E. It can be left off.
- The fake cutter: its voltage output (about 5% by calculation), its step counting, and the two back-to-back optocouplers that act as the arc OK contact. Each sees 5 V the wrong way round while the other conducts; the LTV-817's limit is 6 V, taken from memory, so check the datasheet.

## FluidNC settings and their tests

[firmware/README.md](../firmware/README.md) explains the settings and the G-code rules. Worth knowing before changing anything:

- **The tests run the real FluidNC v4.0.3,** built for Linux around a simulated table. On a Mac, let GitHub run them or use an Ubuntu 24.04 container: the build needs g++ 13.
- **The simulated switches always agree with the settings file,** whatever polarity it gives. So `test_pins` also holds the expected wiring by hand. Change both only when the real wiring changes.
- **Comments in `config.yaml` need their own line.** FluidNC reads one after a value as part of the value.
- **Pause (feed hold) leaves the torch on.** The height control fault uses the safety-door input because that also turns the torch off. FluidNC has only one such input, so there is no pause button yet. Input gpio.39 is kept for it.
- **Arc OK is on gpio.14,** through the THC board. It was on gpio.35 in earlier plans, and that input is now free.
- **The test G-code is not a cut chart.** Its speeds, heights and pierce time are placeholders, as is the 1.0 mm probe switch travel.
- **Not decided yet:** which program makes the G-code. Whatever it is has to follow the G-code rules in the firmware README. [Kerf](https://github.com/TomTF/kerf), by the author of the reference height control project, is made for FluidNC plasma tables and worth a look.

## Setting up on the Mac

- **Repository:** `git clone https://github.com/mcfitz2/plasma-cutter`. The old `thc-handoff.zip` is out of date; don't use it.
- **KiCad:** `pcb/kicad_rules.py` needs `kicad-cli` from KiCad 8 or newer. On a Mac it is normally at `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`; add that folder to `PATH`.
- **The other board scripts are Linux-only for now.** `check_boards.py` and `generator/` use KiCad 7's Python module and its libraries in `/usr/share/kicad`. Let GitHub run the checks, or use an Ubuntu 24.04 container. Moving them to a newer KiCad is a reasonable cleanup, but keep the self-tests passing.
- **Saving a board in a newer KiCad converts it,** and KiCad 7 can't open it afterward. That would break `check_boards.py` in CI. Move the checks first.
- **Fusion:** turn on the MCP server under Preferences > General > API, then add it to Claude Code.
- **Design doc:** the working copy is the Claude doc "Fold-away CNC plasma cutter: design doc". `docs/design-doc.md` is a copy of it, so change both. They were brought back in line on 24 Dec 2026.
- **Skills:** the user's Claude account has skills for this work: `fusion-360-design`, `design-printed-part`, `design-laser-cut-part` and `prepare-print-model`. They hold his design rules, hole sizes and SendCutSend limits. Check that they are available in Claude Code, and load the matching one before designing a part.

## CAD files

Board models are on the Mac in `~/Documents/THC boards 3D/`. The current ones are **THC cutter board rev G with test pins**, **THC board rev F** and **Z interposer rev E**. The interposer board is now rev F; its model has not been exported, so J7 is missing from it. There is no model of the fake cutter. Older revisions there can be ignored.

The only cut file so far is `Y carriage plate 5052 0.187in rev2.dxf`, in `~/Pictures/plasma-cutter-screenshots/`. Compare it with the model before using it. That folder also has pictures from the whole design; many show older versions.

In Fusion:

- **"Fold-away plasma cutter"** holds the whole machine. The cutter board, its box, screws, inserts and tape are in "THC cutter board assembly", inside "Cart assembly".
- **"6-pack FluidNC controller with modules and drivers"** is a separate document, linked into the first. The THC board and Z interposer live there. Edit that document, save it, wait for the upload, then update the link in the main assembly.

Moving the machine in the model:

- X, Y, Z and the torch float have slider joints with real limits: X 778 mm, Y 609 mm, Z 62 mm, float 3 mm. The "Table fold" joint turns 0 to 90°.
- **Park X before folding,** in the model and on the real machine: 160 to 480 mm from its left hard stop. Outside that range the arm hits the cart's feet or casters.
- The table is fixed in the model, so the cart is the part that turns.
- Put every joint back to its home position after a check.

Two leftovers were open in Fusion when this was written:

- An extra "6-pack" window (version 2) that shows unsaved changes. Close it **without** saving.
- The main assembly also shows unsaved changes. These are only view changes; version 168 has all the work.

### Exporting a board as STEP

Export with `kicad-cli pcb export step --subst-models --user-origin 100x100mm`. Every board's top left corner is at (100, 100) mm, so the model lands with that corner at the origin. KiCad 10 finds the other models only if the `${KICAD6_3DMODEL_DIR}` and `${KICAD7_3DMODEL_DIR}` in the copy are replaced with the real folder. Three parts on the cutter board need a different model first, set on a copy of the board:

| Part | Model |
| --- | --- |
| J2 | `Raspberry Pi Pico R3 - official.step` from the folder above, offset (−1.61, −49.63, 3.04), rotated (−90, 0, 0). Keep the pin header model too |
| J3 | KiCad's `Connector_RJ.3dshapes/RJ45_Amphenol_RJHSE538X` |
| U2 | A plain 19.5 × 9.8 × 12.5 mm box; KiCad has no model for it. Export "H0505S-1WR3" from the Fusion model |

## Fusion scripting: what went wrong before

- `print()` output may not come back. Raising an exception with the data works, but **a script that raises undoes all its changes**. Read and write in separate scripts, or write the results to a file.
- **Save before opening another version of a file.** Opening an old version and closing it once closed the unsaved working copy too.
- A script that times out has often finished. Check before running it again.
- An open dialog in Fusion blocks scripts. Ask the user to press Esc.
- The API works in centimeters, joint values and limits included.
- Read a new part's bounding box in a separate script. In the script that creates it, the numbers are stale.
- Don't delete the first instance of a part that others were copied from. The copies lose their source.
- Fusion adds " (1)" to some feature names, so match on the start of the name.
- For long checks, write the results to a file in `~/Pictures/plasma-cutter-screenshots/` and read that.
- In overlap checks, leave out faces that only touch. Threads, heat-set inserts and belt teeth overlap on purpose. If a check finds nothing, prove it can find an overlap you know about.
- To place copies of a part, add them with an explicit position. Copying an existing part's transform put them in the wrong place, and moving parts afterward added a new timeline warning.
- Eight older timeline warnings are normal in the main assembly: Planar 5, Position2, 3, 5, 8, 9 and 10, and "X limit switch 4.5 mm left".
- After any change, compare the rest of the assembly's positions with what they were before.

## Working with the board files

- `generator/boards.py` is the source for the schematics, connection lists and parts lists. If you edit a schematic in KiCad, change the script to match, or CI fails.
- Running `boards.py` resets the project files and their design rules. That is how the interposer once lost its rules. Lay out every board again afterward, or restore the `.kicad_pro` files from git.
- Routing is automatic except the arc divider and the measuring line, and can differ from run to run. Always rerun the checks. The fake cutter is routed entirely by its script. Freerouting was not available when the interposer's J7 was added, so `interposer.py pcb add-tap` added it to the routed rev E layout by hand; a full re-route would also work.
- The part overlaps in `ALLOWED_OVERLAPS` are intentional.
- Silkscreen warnings were never cleaned up.

## Loose end

The `pcb-files` branch on GitHub matches the first version of the boards on `main` and can be deleted.
