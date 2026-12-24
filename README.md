# Fold-away CNC plasma cutter

A 24 × 24 in CNC plasma cutter that folds up on its own rolling cart. It is meant to be built at home without machine tools: laser-cut and bent steel, MIG welds, 3D prints and aluminum extrusion.

![The machine in CAD](docs/images/machine.jpg)

**Status: design stage.** The CAD model is finished, but nothing has been built, wired or cut. The firmware settings have only run in a simulation.

| | |
| --- | --- |
| Motion | X beam along the back of the table, rigid Y arm on the X carriage, floating-head Z |
| Table | Open slats; machine and table turn 90° together for storage |
| Cutter | Hynade CUT60DN with its hand torch |
| Controller | [FluidNC](https://github.com/bdring/FluidNC) on Bart Dring's [6-Pack](https://github.com/bdring/6-Pack_CNC_Controller) board |
| Torch height | Probed before each cut, then held by a separate height control board |

## What is here

- [docs/design-doc.md](docs/design-doc.md): the design, parts lists, wiring and open questions
- [docs/handoff.md](docs/handoff.md): current state, next steps and lessons learned
- [firmware/](firmware/): the FluidNC settings, what to check on the real machine, and the tests
- [pcb/](pcb/): the three torch height control boards as KiCad projects, with their checks
- [gcode/](gcode/): a test program that shows the start and end of a cut
- [tools/fluidnc-host/](tools/fluidnc-host/): builds the real FluidNC for a PC around a simulated table

## Testing the firmware settings

GitHub builds FluidNC for Linux on every push, loads `firmware/config.yaml` into it and runs G-code through it. To do the same at home, on Linux or WSL with git, make, g++ 13 and Python 3:

    bash tools/fluidnc-host/build.sh
    python3 firmware/test_firmware.py

## Safety

A plasma cutter carries lethal voltage, and makes sparks, fumes and light that harms eyes. This is one person's unfinished design, shared as is. Check everything yourself before building or powering any of it.

## Credits

The firmware test tool comes from [Kerf](https://github.com/TomTF/kerf) by Thomas Fischer (MIT license, kept in [tools/fluidnc-host/LICENSE](tools/fluidnc-host/LICENSE)). The height control scheme follows his [ESP32-THC](https://github.com/TomTF/thc). FluidNC (GPLv3) is downloaded when the test is built and is not part of this repository.

No license has been chosen yet for the rest of the repository.
