# Torch height control boards

Three small two-layer boards, drawn in KiCad and laid out for JLCPCB's cheapest options. The [design doc](../docs/design-doc.md) explains how the height control works.

**Status: not built.** The schematics and layouts are finished, but no board has been ordered or tested. The firmware for the Pico and the ESP32 is in [thc-firmware/](../thc-firmware/).

![Cutter board in its printed box, lid off](../docs/images/cutter-board.jpg)

| Board | Size | What it does |
| --- | --- | --- |
| [cutter-board/](cutter-board/) (rev G) | 91 × 57 mm | Sits on the plasma cutter. Divides the arc voltage by about 123, reads it with a Raspberry Pi Pico and sends it over Cat5 as RS-485 at 9600 baud |
| [thc-board/](thc-board/) (rev F) | 44.5 × 72.5 mm | Plugs into 6-Pack module socket 4. A 38-pin ESP32 dev board reads the voltage and moves Z to hold the torch height |
| [z-interposer/](z-interposer/) (rev E) | 22.6 × 29.6 mm | Sits under the Z stepper driver. Switches Z step and direction between FluidNC and the THC board |

Each folder holds the KiCad project, a PDF of the schematic, the parts list (`-bom.csv`, with JLCPCB numbers and what to solder by hand), and the connection list the schematic was generated from.

## Danger: arc voltage

- Half of the cutter board sits at arc voltage, up to about 300 V. **Never plug USB into the Pico while the cutter is powered.**
- On the cutter board, the 2-way terminal block (J1) carries arc voltage. The 4-way one (J4) is wired to the Cat5. **Never swap them.**
- At least 6 mm of bare board separates the two sides. Only U2 (isolated supply) and U3 (optocoupler) cross it.

## Wiring

**Cat5, cutter board to THC board**

| RJ45 pins | Signal |
| --- | --- |
| 1, 2 | RS-485 A, B |
| 3, 6 | Arc OK contact |
| 4, 5 | Torch start |
| 7, 8 | +5 V, ground |

Use shielded cable. On the THC board, screw terminal J2 is numbered like the RJ45 pins.

**Cutter board terminals:** J1 pin 1 is work (+) and pin 2 is torch (−). J4 pins 1 and 2 are torch start, and pins 3 and 4 are arc OK.

**9-wire cable, THC board J4 to interposer J5, pin 1 to pin 1:** ground, FluidNC Z step, FluidNC Z direction, THC step, THC direction, switch select, select read-back, X step, Y step.

**Pico:** GP0 (pin 1) sends the serial data, GP26 (pin 31) reads the arc voltage, VSYS (pin 39) takes 5 V.

**ESP32:**

| GPIO | Signal | GPIO | Signal |
| --- | --- | --- | --- |
| 36 | Arc OK | 27 | Select read-back |
| 39 | THC enable | 22, 21 | SCL, SDA for an optional display (J6) |
| 34, 35 | FluidNC Z step, direction | 19 | Fault |
| 32, 33 | X step, Y step | 18 | Switch select |
| 25, 26 | THC step, direction | 17, 16 | Status LED, RS-485 receive |

Use a WROOM dev board with chip revision 3.0 or newer; the firmware does not start on older ones. A WROVER uses GPIO 16 and 17 itself.

## Mounting

Positions are measured in mm from the top left corner of the board, x then y.

- **Cutter board:** M3 holes at (3.5, 3.5), (87.5, 3.5), (3.5, 53.5) and (87.5, 53.5).
- **THC board:** 3.5 mm hole at (3.8, 41.56), over the support post of module socket 4, and an M3 hole at (40.7, 3.8). Socket 5 stays free.
- **Interposer:** no holes; the driver socket holds it. It shifts the driver 2.54 mm sideways.

## Checks

GitHub runs these whenever a board changes:

- **Wiring:** the schematic and the layout both match the connection list, with nothing left unrouted.
- **Isolation:** the copper gap on the cutter board is at least 6 mm, and only U2 and U3 touch both sides. The 300 V resistor strings stay 1.5 mm from other copper.
- **Parts:** the board, parts list and bill of materials agree, and every part JLCPCB places has an order number.
- **Factory limits:** two layers, under 100 mm, with tracks and holes that JLCPCB can make.
- **KiCad's own rules:** the electrical and design rules checks, run with KiCad 9.
- **The checks themselves:** copies of the cutter board are broken on purpose, to prove the faults are caught.

Each run also exports Gerbers, drill files, part positions and parts lists as a `factory-files` download on the workflow's page. Look them over before ordering: nobody has built from them yet, and part rotations usually need fixing in JLCPCB's preview.

To run the checks at home on Ubuntu 24.04:

    sudo apt install --no-install-recommends kicad kicad-symbols kicad-footprints python3-shapely
    /usr/bin/python3 pcb/check_boards.py

`pcb/kicad_rules.py` needs KiCad 8 or newer.

## Changing a board

The schematics are generated from [generator/boards.py](generator/boards.py), and the layouts from the other scripts beside it:

    python3 pcb/generator/boards.py pcb
    FREEROUTING_JAR=freerouting-1.9.0.jar /usr/bin/python3 pcb/generator/cutter.py pcb

The second command needs KiCad 7, Java, xvfb and [Freerouting 1.9.0](https://github.com/freerouting/freerouting/releases/tag/v1.9.0). Routing can come out differently each time, so run the checks afterward. `boards.py` also resets the project files, so lay out every board again after running it. If you edit in KiCad instead, change `boards.py` to match, or the check against the generator will fail.

## Bench testing with a signal generator

The cutter board has four single header pins to clip onto. Each pair is at least 5 mm apart so alligator clips don't touch. Snap the pins off any 2.54 mm header strip.

| Point | Connects to | Use |
| --- | --- | --- |
| TP1, TP2 | Divided arc voltage and its ground, on the arc side | Signal generator in |
| TP3, TP4 | Serial data after the optocoupler and its ground, on the cable side | Scope |

**Danger: only use these with the cutter unplugged and both J1 wires removed.** With the cutter connected, TP1 and TP2 are at arc voltage, and a clip would put arc voltage on the scope or generator, or tie the arc circuit to earth. Take the clips off and close the box before reconnecting the cutter.

1. Power the board from the Cat5 side first, at 5 V.
2. Check how the generator shows its output. The board is a light load, about 8 kΩ, so a generator with a 50 Ω output delivers nearly its full voltage whatever the load setting. The setting only changes the number on its screen. Set to High Z, the screen is right. Set to 50 Ω, the real voltage is twice what the screen shows. Measure it with the scope before connecting.
3. Clip the generator to TP1 and its ground to TP2. The Pico sees the voltage as an arc voltage 123 times as large:

   | Real voltage at TP1 | Screen, High Z | Screen, 50 Ω | Reads as |
   | --- | --- | --- | --- |
   | 0.5 V | 0.5 V | 0.25 V | 61 V |
   | 0.81 V | 0.81 V | 0.41 V | 100 V |
   | 1.0 V | 1.0 V | 0.5 V | 123 V |
   | 2.0 V | 2.0 V | 1.0 V | 246 V |
   | 2.44 V | 2.44 V | 1.22 V | 300 V |

4. Start with a steady voltage. To imitate a changing arc, use a slow sine wave, 10 Hz or less, with an offset that keeps it above 0 V. Below 0 V the board just reads zero; R12 limits the current, so ±2.5 V does no harm.
5. Look at TP3 for the 9600 baud signal. It swings between 0 and 3.3 V. If the scope and generator are one instrument, their grounds are usually joined inside. Clipping to TP2 and TP4 together then bridges the isolation, which is fine on the bench and dangerous with the cutter connected.

This skips the ten 100 kΩ resistors. Check those with a meter: with the power off, J1 should measure about 1 MΩ across its two terminals.

Don't use a 2.5 V generator for the step inputs on the THC board. They need about 2.5 V to read as high, which leaves no margin.

## Parts to solder by hand

Buy these from LCSC. The order numbers are also in the parts lists. One set for all three boards costs about $15 before shipping, counting minimum quantities (prices from 2026-12-25).

| Part | Order number | Needed |
| --- | --- | --- |
| RJ45 jack, KH-RJ45-56-8P8C | C2683359 | 1 |
| 2-way 5 mm terminal, WJ126V-5.0 (cutter board J1, arc voltage) | C8404 | 1 |
| 4-way 5 mm terminal, WJ126V-5.0 | C2931152 | 1 |
| 8-way 2.54 mm terminal, KF128-2.54 | C474926 | 1 |
| 2-way 2.54 mm terminal, KF128-2.54 | C474920 | 1 |
| Resettable fuse, Bourns MF-R050 | C208476 | 1 |
| Isolated supply, H0505S-1WR3 (Murata's MEJ1S0505SC has the same pin layout) | C7500943 | 1 |
| 40-pin header strip, cut to length | C2895846 | 3, including 40 pins for the Pico |
| 1x19 socket | C46595981 | 2 |
| 1x8 socket | C46595973 | 2 |
| Interposer: 74HC157D, SOIC-16 | C5609 | 1 |
| Interposer: 100 nF, 10k, 47k and 1k, all 0805 | C49678, C17414, C17713, C17513 | 1, 1, 2, 1 |

- **RJ45:** most jacks don't fit. This one matches the board's holes to within 0.1 mm on its drawing. The Amphenol RJHSE5380 the board was drawn for also fits, but LCSC has none.
- **J1 carries arc voltage, up to about 300 V.** The WJ126V's drawing rates it for 300 V (UL) and 400 V (IEC). Don't swap in a similar-looking terminal without checking: the DB301V, for example, is listed at 300 V, but its drawing says 250 V.

## Before ordering or powering up

- [ ] Look over all three boards in KiCad
- [ ] Check stock again on the day. Lowest on 2026-12-25: 1x19 sockets (260), isolated supply (331), 4-way and 8-way terminals (840 each)
- [ ] Fit the RJ45 jack and screw terminals on the bare boards before soldering anything. Their sizes were checked on the makers' drawings, not on real parts
- [ ] Before soldering the Pico on, power the cutter board and check that `+5V_ISO` is between 4.5 and 5.5 V. Some small parts sit under the Pico and are hard to reach afterward
- [ ] Test the 9600 baud link through the optocoupler on the bench, at TP3 and TP4
- [ ] Trim the interposer cable header's solder tails flush. In the model one dips about 0.4 mm into the capacitor behind the Z socket
