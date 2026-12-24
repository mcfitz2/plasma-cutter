# The real FluidNC on a PC

Builds FluidNC v4.0.3 for Linux around a simulated plasma table, so `firmware/config.yaml` and G-code can be tried without the machine.

This is [Kerf](https://github.com/TomTF/kerf)'s `tools/fluidnc-host` by Thomas Fischer, under the MIT license in [LICENSE](LICENSE). Changes made here to `host.cpp`:

- X and Y home switches, and an alert when an axis runs past one
- control inputs that can be pressed or held at a set time
- an arc that goes out during a cut
- a run ends when an alarm interrupts a line

**Needs** git, make and g++ 13. The first build takes a minute or two and keeps FluidNC's source in `~/.cache/plasma-cutter-fluidnc-host`.

    bash build.sh
    ../../target/fluidnc-host/fluidnc-host ../../firmware/config.yaml ../../gcode/square-with-hole.nc --sheet=-30 --switch=1

The options and the output are described at the top of `host.cpp`. FluidNC itself (GPLv3) is not part of this repository.
