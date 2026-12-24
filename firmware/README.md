# Firmware settings

[config.yaml](config.yaml) is the FluidNC v4.0.3 configuration for this machine. It passes the simulation tests but has never run on the real controller.

## Check on the real machine first

Do this with the torch cable unplugged from the cutter. The board starts locked until it is homed; `$X` unlocks it for the first jogs.

1. **Drivers.** Read the chips. The settings assume DRV8825 drivers at 1/32 step. For A4988 drivers use `53.3333` steps/mm for X and Y and `80` for Z.
2. **Motors.** The settings assume 1.8° motors (200 steps a turn). Jog 100 mm and measure.
3. **Directions.** +X is right, +Y is away from the beam, +Z is up. Add `:low` to `direction_pin` for an axis that runs backwards.
4. **Switches.** Send `$Limits` and press each switch by hand: X, Y and probe. Do this before homing. The settings expect normally closed switches.
5. **E-stop.** With USB connected, press it. FluidNC should report a hard stop.
6. **Torch relay at power-up.** Watch its light while the board starts and restarts. It must stay off.
7. **Height control board.** Check that arc OK pulls gpio.14 low and a fault drives gpio.15 high.
8. **Homing.** Raise Z first: there is no Z switch, and `$H` moves X and Y with the torch wherever it is.

Wi-Fi details are not in `config.yaml`. Set them on the controller with `$Sta/SSID=` and `$Sta/Password=`, and never commit them.

## Position and travel

| Axis | Homes at | Range | Real travel between stops |
| --- | --- | --- | --- |
| X | right end | 0 to 768 mm | 778 mm |
| Y | far end of the arm | 0 to 590 mm (23.2 in) | 609 mm |
| Z | not homed | no soft limits | 62 mm |

Y loses 19 mm because its switch trips about 10 mm before the stop, the axis backs off 3 mm, and 6 mm stays free at the beam end.

## Writing G-code for this machine

[square-with-hole.nc](../gcode/square-with-hole.nc) follows these rules:

- **Probe slowly, about F300.** The motors run on after the switch closes: about 0.6 mm at F300 and 2.3 mm at F1000. The head floats only 3 mm.
- **After `G38.2`, go back with `G53 G0 Z#5063`** before setting zero. The torch does not stop where the switch closed.
- **Set zero with `G10 L20 P1 Z-<switch travel>`.** Measure that travel on the real head; the example uses 1.0 mm.
- **Give X and Y again after a probe.** Probing leaves them rounded to a motor step, and an arc straight after can fail with error 33.
- **Height control:** `M62 P0` once the torch is moving at cut height, `M63 P0` after `M5`. Then raise Z more than 8 mm before lowering or probing, or the height control reports a fault.
- **Run jobs from the SD card.** Arc noise can drop a USB link in the middle of a cut.
- **Plain ASCII only.**

## Things to know about FluidNC

- **Do not use Pause (feed hold) during a cut.** The motors stop but the torch stays on. The height control fault therefore uses the safety-door input, which also turns the torch off.
- **After a fault, the current cut is lost.** Cycle start moves on along the cut with the torch off; the torch lights again at the next `M3`. Stop the job and restart it from that cut.
- **A lost arc or no sheet ends the job** with an alarm and the torch off.
- **An E-stop drops the torch.** It cuts motor power and the Z belt cannot hold the weight.

## What the tests cover

`test_firmware.py` checks that the settings load without a complaint, that the pins match the wiring table, homing and soft limits, and probe, pierce and cut heights. It also checks that the torch goes off for an E-stop, a lost arc, an arc that never lights, a missing sheet and a height control fault.

They cannot check the electronics, the shift register that drives the motors, start-up pulses, missed steps, electrical noise, the height control boards or the cut itself. The simulated switches always behave.
