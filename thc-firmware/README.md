# Height control firmware

Rust firmware for the [torch height control boards](../pcb/). It has never run on a real board.

| Folder | What it is | State |
| --- | --- | --- |
| [cutter-board/](cutter-board/) | Raspberry Pi Pico firmware: measures the arc voltage and sends it | Written, passes on an emulated chip |
| [arc-link/](arc-link/) | The voltage math and the serial frames, shared by both boards | Written and tested |
| [height-control/](height-control/) | The height control itself, without any hardware: when to take over Z, how far to move, when to stop | Written, passes on a simulated machine |
| [thc-board/](thc-board/) | ESP32 firmware: connects the height control to the pins | Written, starts on an emulated chip |
| [cutter-model/](cutter-model/) | A pretend plasma cutter, without any hardware, for the bench fixture | Written and tested |
| [fake-cutter/](fake-cutter/) | ESP32 firmware for the [fake cutter board](../pcb/#bench-testing-the-whole-chain-with-the-fake-cutter), and the laptop test script | Written, starts on an emulated chip |

## What the Pico does

Every 5 ms it averages 512 samples of the arc voltage and sends one four-byte frame at 9600 baud. The frame layout is at the top of [frame.rs](arc-link/src/frame.rs). A frame says whether the reading is valid, whether it hit the top of the range (406 V), or whether the converter failed.

If the program hangs, the line goes silent and the watchdog restarts the Pico within about 0.1 s. **The THC board must hold the torch height whenever frames stop, fail their checksum or are not marked valid.**

The voltage is not calibrated here. The Pico can't be reached once the board is live, so the correction belongs in the THC board's settings.

The green LED blinks slowly (once a second) when all is well and fast when the converter reports errors.

## Loading it onto the Pico

**Never plug USB into the Pico while the plasma cutter is powered.** Load the program before soldering the Pico to the board.

    cargo install elf2uf2-rs --version 2.2.0
    cd thc-firmware/cutter-board
    cargo run --release

Version 2.1.1 rejects the program with "Unrecognized ABI". Hold BOOTSEL while plugging the Pico in, then run the last command. This is for the original Pico (RP2040), not the Pico 2.

## What the ESP32 does

It decides 200 times a second who drives the Z motor. The [design doc](../docs/design-doc.md) describes the states. The code follows Thomas Fischer's [ESP32-THC](https://github.com/TomTF/thc) (MIT license) in its states and starting values.

If the program crashes or hangs, the watchdog restarts the ESP32 within about 0.1 s. Its pins let go, and the interposer gives Z back to FluidNC. If height control was still enabled, the board then reports a fault, which stops the machine and turns the torch off.

Faults clear when height control is switched off (`M63 P0`, or a FluidNC reset).

The status LED is off when FluidNC drives Z, blinks slowly while waiting or holding, stays on while correcting, and blinks fast on a fault.

**After every cut, raise Z more than 8 mm before lowering or probing.** The board uses that move to give Z back at the right height. Lowering first is a fault.

## Loading it onto the ESP32

Load it before plugging the dev board into the THC board. It needs the original ESP32, chip revision 3.0 or newer; the library does not support older ones, and they refuse to start the program. This shows the revision:

    espflash board-info

Then:

    cargo install espup espflash
    espup install
    . ~/export-esp.sh
    cd thc-firmware/thc-board
    cargo run --release

**Never plug USB into the ESP32 or open its serial port during a cut.** That can restart it.

## Settings

Type commands on the ESP32's USB serial port, at 115200 baud: `help`, `status`, `watch`, `show`, `set NAME VALUE`, `save` and `defaults`. Settings only change while height control is off. The Wi-Fi setup page from the design is not written.

Check these before the first cut, with the torch cable unplugged:

1. **Z direction.** Type `watch` and jog Z up. The `z` count must go up. If it goes down, `set up_level 1`. **With the wrong value the torch moves away from the right height instead of toward it, into the sheet or far above it.**
2. **Steps per mm.** `z_steps` and `xy_steps` must match FluidNC. A 10 mm jog up must add 10 × `z_steps` to the count.
3. **Inputs.** `M62 P0` must show `enable 1`, and `M63 P0` must show `enable 0`.
4. **Voltage.** On the first cuts, compare the reading with a meter on the arc voltage port. Correct it with `volt_scale` and `volt_offset`.

The other starting values are guesses until the first cuts.

## Tests

    (cd thc-firmware/arc-link && cargo test)
    (cd thc-firmware/cutter-board && cargo build --release)
    (cd thc-firmware/cutter-board/sim && npm ci && npm test)
    (cd thc-firmware/height-control && cargo test)
    (cd thc-firmware/thc-board && cargo build --release && python3 sim/run.py path/to/qemu-system-xtensa)
    (cd thc-firmware/cutter-model && cargo test)
    (cd thc-firmware/fake-cutter && cargo build --release && python3 sim/run.py path/to/qemu-system-xtensa)

The third one runs the real program on an emulated RP2040. It sets the converter input and checks the serial output, a failed converter, a stuck converter and the pin settings.

The height control tests run whole cuts on a simulated machine: warped sheet, corners, gaps, lost readings, a stuck switch and a restart in the middle of a cut.

The last one starts the real ESP32 program on [Espressif's emulator](https://github.com/espressif/qemu/releases). It checks the console, the readings from the serial link and the saved settings. That emulator has no step counters and can't move the input pins, so **the step counters, the step pulses and the pins are untested until there is a real board.**

GitHub runs all of them.

The emulators can't check the optocoupler, electrical noise or the accuracy of the real converter.

## The fake cutter

The [fake cutter board](../pcb/#bench-testing-the-whole-chain-with-the-fake-cutter) stands in for the plasma cutter on the bench. **Use it only with the plasma cutter unplugged from the cutter board.**

Load its program like the THC board's, from `thc-firmware/fake-cutter`. It starts out behaving like a cutter: the arc OK contact closes 0.4 s after the torch start loop, and the voltage follows the torch height. Its light blinks slowly with the arc off and stays on with it on.

Type commands on its USB serial port, at 115200 baud:

| Command | What it does |
| --- | --- |
| `status`, `watch` | Show the state once, or 10 times a second |
| `show`, `set NAME VALUE` | List or change the settings. Nothing is saved |
| `arc on`, `arc off` | Close or open arc OK by hand |
| `volts VALUE` | Hold one arc voltage by hand |
| `auto` | Go back to behaving like a cutter |
| `zero` | Call this Z position and encoder count 0 |

A status line looks like this. `torch` and `plate` are in mm since the arc lit, and `gap` is the difference: a working height control keeps it near zero.

    t=12345 mode=auto trigger=1 arc=1 volts=120.4 z=-37 torch=-0.231 plate=-0.280 gap=+0.049 enc=0

`z_steps` and `up_level` must match the THC board's settings. `trim` corrects the voltage after comparing it with a meter at TP1 (100 V should be 0.813 V there).

**The laptop test** checks the chain one link at a time and stops at the first failure:

    pip install pyserial
    python3 thc-firmware/fake-cutter/bench/bench_test.py --fixture PORT --thc PORT --fluidnc PORT

| Ports given | What it checks |
| --- | --- |
| `--fixture` only | The fake cutter answers |
| `--thc` too | 60 to 200 V arrives at the THC board within 8%, and so does arc OK |
| `--fluidnc` too | `M3` closes the torch start loop and FluidNC sees arc OK. A 2 mm Z jog reaches the driver socket as 320 steps upward. In a 20 second pretend cut, the torch follows the plate to within 0.3 mm |
| `--estop` | Asks you to press the E-stop with the torch on, and checks that the loop opens |

**With `--fluidnc` the motors move:** Z up 2 mm and back, then X 150 mm and back, with a 10 mm Z raise after the cut. Opening the THC board's serial port can restart it, which is fine on the bench.

The script has only been run against the emulated fake cutter, never against real boards, FluidNC or the THC board. The emulator has no step counters, no PWM and no pins, so **the fake cutter's voltage output, step counting and contacts are untested until there is a real board.**

## Known weak spots

The RP2040's converter has a flaw at four fixed values: 512, 1536, 2560 and 3584 (erratum RP2040-E11, no fix or workaround). With this board's divider they fall at about 51, 152, 254 and 355 V. R11 on the cutter board is 8.2 kΩ to keep them away from the usual cutting voltages: with 10 kΩ, one fell at 125 V. Height control could still respond poorly near 152 V.

If R11 changes, change the value in [measure.rs](arc-link/src/measure.rs) too.
