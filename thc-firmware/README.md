# Height control firmware

Rust firmware for the [torch height control boards](../pcb/). It has never run on a real board.

| Folder | What it is | State |
| --- | --- | --- |
| [cutter-board/](cutter-board/) | Raspberry Pi Pico firmware: measures the arc voltage and sends it | Written, passes on an emulated chip |
| [arc-link/](arc-link/) | The voltage math and the serial frames, shared by both boards | Written and tested |
| THC board | ESP32 firmware: the height control itself | Not written |

## What the Pico does

Every 5 ms it averages 512 samples of the arc voltage and sends one four-byte frame at 9600 baud. The frame layout is at the top of [frame.rs](arc-link/src/frame.rs). A frame says whether the reading is valid, whether it hit the top of the range (333 V), or whether the converter failed.

If the program hangs, the line goes silent and the watchdog restarts the Pico within about 0.1 s. **The THC board must hold the torch height whenever frames stop, fail their checksum or are not marked valid.**

The voltage is not calibrated here. The Pico can't be reached once the board is live, so the correction belongs in the THC board's settings.

The green LED blinks slowly (once a second) when all is well and fast when the converter reports errors.

## Loading it onto the Pico

**Never plug USB into the Pico while the plasma cutter is powered.** Load the program before soldering the Pico to the board.

    cargo install elf2uf2-rs --version 2.2.0
    cd thc-firmware/cutter-board
    cargo run --release

Version 2.1.1 rejects the program with "Unrecognized ABI". Hold BOOTSEL while plugging the Pico in, then run the last command. This is for the original Pico (RP2040), not the Pico 2.

## Tests

    (cd thc-firmware/arc-link && cargo test)
    (cd thc-firmware/cutter-board && cargo build --release)
    (cd thc-firmware/cutter-board/sim && npm ci && npm test)

The last one runs the real program on an emulated RP2040. It sets the converter input and checks the serial output, a failed converter, a stuck converter and the pin settings. GitHub runs all of them.

The emulator can't check the optocoupler, electrical noise or the accuracy of the real converter.

## Known weak spot: 125 V

The RP2040's converter has a flaw at four fixed values: 512, 1536, 2560 and 3584 (erratum RP2040-E11, no fix or workaround). With the present divider they fall at about 42, 125, 208 and 292 V. 125 V is within the usual range for cutting steel, so height control could respond poorly there.

Changing R11 on the cutter board from 10 kΩ to 8.2 kΩ would move them to about 51, 152, 254 and 355 V, and raise the top of the range from 333 V to 406 V. That needs a board change and a new value in [measure.rs](arc-link/src/measure.rs). It has not been decided.
