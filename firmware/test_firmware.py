#!/usr/bin/env python3
"""Runs firmware/config.yaml and the G-code on the real FluidNC, built for the PC.

    bash tools/fluidnc-host/build.sh && python3 firmware/test_firmware.py

Only the table is simulated: motors, switches, the floating head and the arc.
"""
import math
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = ROOT / "target/fluidnc-host/fluidnc-host"
CONFIG = ROOT / "firmware/config.yaml"
SQUARE = ROOT / "gcode/square-with-hole.nc"

SHEET = -30.0   # machine Z of the sheet in these runs
SWITCH = 1.0    # way of the floating head until its switch closes, as in the G-code
FLOAT = 3.0     # the head hits its solid stop after this much


class Run:
    """One program on the simulated machine."""

    def __init__(self, program, *options, sheet=SHEET, bare=False):
        with tempfile.NamedTemporaryFile("w", suffix=".nc") as f:
            f.write(program)
            f.flush()
            command = [str(HOST), str(CONFIG), f.name, f"--sheet={sheet}", f"--switch={SWITCH}",
                       "--max-time=600", *(["--bare"] if bare else []), *options]
            self.text = subprocess.run(command, capture_output=True, text=True, timeout=120, check=True).stdout
        self.codes, self.said, self.events, self.end = [], [], [], None
        for line in self.text.splitlines():
            word, _, rest = line.partition(" ")
            if word == "sent":
                self.codes.append(int(rest.split()[1]))
            elif word == "say":
                self.said.append(rest)
            elif word == "at":
                t, x, y, h, what = rest.split()
                self.events.append((float(t), float(x), float(y), float(h), what))
            elif word == "end":
                self.end = rest.split()

    def all(self, what):
        return [e for e in self.events if e[4] == what]

    def cutting(self):
        """Positions while the torch is on, one list per cut."""
        cuts, on = [], False
        for e in self.events:
            if e[4] == "torch_on":
                on = True
                cuts.append([])
            if on:
                cuts[-1].append(e)
            if e[4] == "torch_off":
                on = False
        return cuts


class Config(unittest.TestCase):
    def test_loads_without_a_complaint(self):
        run = Run("G4 P0.01\n")
        bad = [s for s in run.said if re.search(r"\[MSG:\s*(ERR|WARN)|ignored|unknown", s, re.I)]
        self.assertEqual(bad, [], run.text)
        self.assertEqual(run.end[0], "done", run.text)

    def test_pins(self):
        """The wiring table in the design doc. No pin twice, and the boot pins stay free.

        The simulated switches follow whatever polarity the file gives, so the wiring's own
        polarity is written down here: :low = normally closed switch, or low while active."""
        pins = {}
        path = []
        for line in CONFIG.read_text().splitlines():
            line = line.split("#")[0].rstrip()
            if not line:
                continue
            depth = (len(line) - len(line.lstrip())) // 2
            key, _, value = line.strip().partition(":")
            path = path[:depth] + [key]
            m = re.match(r"\s*((?:gpio|i2so)\.\d+)(\S*)", value)
            if m:
                self.assertNotIn(m[1], pins, "used twice")
                pins[m[1]] = ".".join(path) + m[2]
        self.assertNotIn("gpio.2", pins)
        self.assertNotIn("gpio.12", pins)
        for pin, use in {
            "gpio.33": "axes.x.motor0.limit_pos_pin:low",
            "gpio.32": "axes.y.motor0.limit_pos_pin:low",
            "gpio.34": "probe.pin:low",
            "gpio.25": "control.estop_pin:low",
            "gpio.36": "control.cycle_start_pin",
            "gpio.26": "PlasmaSpindle.enable_pin",
            "gpio.14": "PlasmaSpindle.arc_ok_pin:low:pu",
            "gpio.13": "user_outputs.digital0_pin",
            "gpio.15": "control.safety_door_pin:pd",
        }.items():
            self.assertEqual(pins.get(pin), use)


class Homing(unittest.TestCase):
    def test_x_and_y_find_their_switches(self):
        run = Run("$H\nG53 G0 X760 Y580\n", "--switches=300,200", bare=True)
        self.assertEqual(run.end[0], "done", run.text)
        self.assertTrue(run.all("limit_x") and run.all("limit_y"))
        self.assertFalse(run.all("crash_x") or run.all("crash_y"), "ran into the hard stop")
        self.assertAlmostEqual(float(run.end[2]), 760, delta=0.02)
        self.assertAlmostEqual(float(run.end[3]), 580, delta=0.02)

    def test_works_from_the_far_corner(self):
        run = Run("$H\n", "--switches=776,599", bare=True)
        self.assertEqual(run.end[0], "done", run.text)
        self.assertAlmostEqual(float(run.end[2]), 768, delta=0.02)
        self.assertAlmostEqual(float(run.end[3]), 590, delta=0.02)

    def test_soft_limits_stop_a_move_off_the_table(self):
        for move in ("X-5", "X775", "Y-5", "Y597"):
            with self.subTest(move):
                run = Run(f"$H\nG53 G0 {move}\n", "--switches=100,100", bare=True)
                self.assertIn(run.end[0], ("alarm", "error"), run.text)
                self.assertFalse(run.all("crash_x") or run.all("crash_y"))


class Cutting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_ = Run(SQUARE.read_text())

    def test_every_line_is_accepted(self):
        self.assertEqual(set(self.run_.codes), {0}, self.run_.text)
        self.assertEqual(self.run_.end[0], "done")
        self.assertEqual(self.run_.end[-1], "Idle")

    def test_heights(self):
        for h_arc in (e[3] for e in self.run_.all("arc_on")):
            self.assertAlmostEqual(h_arc, 3.8, delta=0.05)
        self.assertEqual(len(self.run_.cutting()), 2)
        for cut in self.run_.cutting():
            height = [e[3] for e in cut if e[4] == "pos"]
            self.assertAlmostEqual(min(height), 1.5, delta=0.05)

    def test_probe_does_not_use_up_the_float(self):
        first = next(i for i, e in enumerate(self.run_.events) if e[3] > 0)
        self.assertGreater(min(e[3] for e in self.run_.events[first:]), -FLOAT + 1.0)

    def test_shape(self):
        hole, outline = self.run_.cutting()
        r = [math.hypot(e[1] - 30, e[2] - 30) for e in hole]
        self.assertAlmostEqual(max(r), 6, delta=0.05)
        xs, ys = [e[1] for e in outline], [e[2] for e in outline]
        for got, want in ((min(xs), 0), (max(xs), 55), (min(ys), 5), (max(ys), 55)):
            self.assertAlmostEqual(got, want, delta=0.05)

    def test_height_control_only_with_the_torch_on(self):
        on, off = self.run_.all("thc_on"), self.run_.all("thc_off")
        self.assertEqual((len(on), len(off)), (1, 1))
        _, outline = self.run_.cutting()
        self.assertTrue(outline[0][0] < on[0][0] < outline[-1][0])
        self.assertLess(off[0][0] - outline[-1][0], 0.1)

    def test_torch_moves_high_between_cuts(self):
        hole, outline = self.run_.cutting()
        between = [e for e in self.run_.events if hole[-1][0] < e[0] < outline[0][0]]
        for a, b in zip(between, between[1:]):
            if math.hypot(b[1] - a[1], b[2] - a[2]) > 0.5:
                self.assertGreater(b[3], 15)


class Failures(unittest.TestCase):
    """Whatever goes wrong, the torch goes off and the job does not carry on."""

    def outline_time(self):
        """A moment in the middle of the outline."""
        cut = Run(SQUARE.read_text()).cutting()[1]
        return (cut[0][0] + cut[-1][0]) / 2

    def stopped(self, run, within, since):
        off = [e for e in run.all("torch_off") if e[0] >= since]
        self.assertTrue(off, "the torch stayed on\n" + run.text[-2000:])
        self.assertLess(off[0][0] - since, within)
        self.assertFalse([e for e in run.all("torch_on") if e[0] > since], "it lit again")

    def test_no_sheet(self):
        """The first probe finds nothing: no torch, no more moves."""
        run = Run("$X\nG21 G91\nG38.2 Z-60 F300\nG90\nM3 S1000\nG1 X20 F1000\n", sheet=-200, bare=True)
        self.assertEqual(run.end[0], "alarm", run.text)
        self.assertFalse(run.all("torch_on"))
        self.assertEqual(float(run.end[2]), 0)

    def test_arc_never_lights(self):
        run = Run(SQUARE.read_text(), "--arc-delay=-1")
        self.assertEqual(run.end[0], "alarm")
        self.stopped(run, 3.2, run.all("torch_on")[0][0])
        moved = [e for e in run.events if e[0] > run.all("torch_on")[0][0] and e[4] == "pos"]
        self.assertFalse(moved, "it moved without an arc")

    def test_arc_goes_out(self):
        run = Run(SQUARE.read_text(), "--arc-lost=1")
        self.assertEqual(run.end[0], "alarm")
        self.stopped(run, 0.5, run.all("arc_off")[0][0])

    def test_estop(self):
        t = self.outline_time()
        run = Run(SQUARE.read_text(), f"--hold=estop,{t}")
        self.assertEqual(run.end[0], "alarm", run.text[-2000:])
        self.stopped(run, 0.1, t)

    def test_height_control_fault(self):
        """It stops and the torch goes off, for as long as the fault lasts."""
        t = self.outline_time()
        run = Run(SQUARE.read_text(), f"--hold=safety_door,{t}", f"--press=cycle_start,{t + 5}", "--max-time=60")
        self.stopped(run, 0.5, t)
        self.assertFalse([e for e in run.all("go") if e[0] > t + 1])

    def test_going_on_after_a_fault(self):
        """Known: FluidNC moves on along the cut but does not light the torch again until the
        next M3. If this fails after a FluidNC update, it may now light without a pierce."""
        t = self.outline_time()
        run = Run(SQUARE.read_text(), f"--press=safety_door,{t}", f"--press=cycle_start,{t + 5}")
        self.stopped(run, 0.5, t)
        self.assertEqual(run.end[0], "done")


if __name__ == "__main__":
    unittest.main(verbosity=2)
