"""Bench test of the whole height control chain, run from a laptop.

The fake cutter board stands in for the plasma cutter. This script talks to it
over USB, and to FluidNC and the THC board if their ports are given, and checks
each link of the chain in turn. It stops at the first check that fails.

BENCH ONLY. The plasma cutter must be unplugged from the cutter board, and both
arc voltage wires removed from its J1.

    pip install pyserial
    python3 bench_test.py --fixture PORT [--thc PORT] [--fluidnc PORT] [--estop]

    --fixture   the fake cutter's ESP32 (always needed)
    --thc       the THC board's ESP32: checks the arc voltage and arc OK arrive
    --fluidnc   the controller: checks torch start, Z steps and a whole pretend cut.
                THE MOTORS MOVE: Z up 2 mm and back, then X 150 mm and back.
    --estop     also asks you to press the E-stop while the torch is on

It has never been run against real boards.
"""
import argparse
import re
import sys
import time

import serial

Z_JOG_MM = 2
CUT_MM, CUT_MM_PER_MIN = 150, 450
SETTLE_S = 4
MAX_GAP_ERROR_MM = 0.3


def fail(text):
    sys.exit(f'FAILED: {text}')


class Port:
    def __init__(self, name):
        self.port = serial.serial_for_url(name, 115200, timeout=0.05)
        self.text = ''

    def wait_for(self, pattern, seconds=3.0, what=None):
        """Waits for text and removes it and all before it."""
        end = time.monotonic() + seconds
        while not (match := re.search(pattern, self.text)):
            if time.monotonic() > end:
                fail(f'no {what or pattern!r} within {seconds} s. Last text:\n{self.text[-400:]}')
            self.text += self.port.read(4096).decode('latin-1')
        self.text = self.text[match.end():]
        return match

    def type(self, line):
        self.text = ''
        self.port.reset_input_buffer()
        self.port.write(line.encode() + b'\r')


class Fixture(Port):
    def command(self, line):
        self.type(line)
        self.wait_for(r'OK', what=f'answer to {line!r} from the fake cutter')

    def status(self):
        self.type('status')
        line = self.wait_for(r't=\d+ [^\r\n]*enc=-?\d+', what='status from the fake cutter').group(0)
        pairs = dict(pair.split('=') for pair in line.split())
        return {name: value if name == 'mode' else float(value) for name, value in pairs.items()}


class Thc(Port):
    def status(self):
        self.type('status')
        match = self.wait_for(r'\| (no readings|([\d.]+) V).*enable (\d) arc (\d) switch (\d)', what='status from the THC board')
        volts = None if match.group(2) is None else float(match.group(2))
        return {'volts': volts, 'enable': int(match.group(3)), 'arc': int(match.group(4)), 'switch': int(match.group(5))}


class FluidNC(Port):
    def send(self, line, seconds=10.0):
        self.type(line)
        match = self.wait_for(r'\b(ok|error:\d+|ALARM:\d+)', seconds, what=f'answer to {line!r} from FluidNC')
        if match.group(1) != 'ok':
            fail(f'FluidNC answered {match.group(1)} to {line!r}')

    def wait_idle(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.text = ''
            self.port.write(b'?')
            state = self.wait_for(r'<(\w+)', what='a status report from FluidNC').group(1)
            if state == 'Idle':
                return
            if state not in ('Run', 'Jog'):
                fail(f'FluidNC went to {state}')
            time.sleep(0.2)
        fail(f'FluidNC still moving after {seconds} s')


def check_fixture(fixture):
    state = fixture.status()
    fixture.command('auto')
    fixture.command('zero')
    print(f"ok   fake cutter answers (torch start loop {'CLOSED' if state['trigger'] else 'open'})")
    return state


def check_voltage(fixture, thc):
    """The pretend arc voltage goes through the cutter board, the Cat5 cable and the THC board."""
    worst = 0.0
    for volts in (60, 100, 150, 200):
        fixture.command(f'volts {volts}')
        time.sleep(1.0)
        read = thc.status()['volts']
        if read is None:
            fail(f'the THC board has no readings at {volts} V: check TP1/TP2, the Cat5 cable and the Pico')
        print(f'     sent {volts} V, THC board reads {read:.1f} V')
        worst = max(worst, abs(read - volts) / volts)
    if worst > 0.08:
        fail(f'the voltage is off by {worst:.0%}; more than the fixture explains (about 5%)')
    print(f'ok   arc voltage arrives, within {worst:.0%}')
    for on in (True, False):
        fixture.command('arc on' if on else 'arc off')
        time.sleep(0.3)
        if thc.status()['arc'] != int(on):
            fail(f"the THC board does not see arc OK go {'on' if on else 'off'}")
    print('ok   arc OK arrives')
    fixture.command('auto')


def check_torch(fixture, fluidnc, estop):
    """M3 closes the torch start loop, the fake arc lights, FluidNC sees arc OK and carries on."""
    if fixture.status()['trigger']:
        fail('the torch start loop is closed before M3')
    fluidnc.send('M3 S1000', seconds=10)
    state = fixture.status()
    if not (state['trigger'] and state['arc']):
        fail(f"after M3: trigger {state['trigger']:.0f}, arc {state['arc']:.0f}")
    print('ok   M3 closes the torch start loop and FluidNC sees arc OK')
    if estop:
        input('     Press the E-stop now, then Enter. ')
        if fixture.status()['trigger']:
            fail('the E-stop did not open the torch start loop')
        print('ok   the E-stop opens the torch start loop')
        input('     Release the E-stop, then Enter. ')
        fluidnc.port.write(b'\x18')
        time.sleep(2)
        fluidnc.send('$X')
        fluidnc.send('G91')
        return
    fluidnc.send('M5')
    time.sleep(0.2)
    if fixture.status()['trigger']:
        fail('the torch start loop is still closed after M5')
    print('ok   M5 opens it again')


def check_z(fixture, fluidnc):
    """A jog up reaches the Z driver socket as the right number of steps in the up direction."""
    steps_per_mm = 160
    fixture.command('zero')
    fluidnc.send(f'$J=G91 Z{Z_JOG_MM} F300')
    fluidnc.wait_idle(10)
    counted = fixture.status()['z']
    fluidnc.send(f'$J=G91 Z-{Z_JOG_MM} F300')
    fluidnc.wait_idle(10)
    back = fixture.status()['z']
    wanted = Z_JOG_MM * steps_per_mm
    if abs(counted + wanted) <= 2:
        fail('Z counts down when jogging up: type "set up_level 1" on the fake cutter and the THC board')
    if abs(counted - wanted) > 2 or abs(back) > 2:
        fail(f'a {Z_JOG_MM} mm jog up gave {counted:.0f} steps, wanted {wanted}; back at {back:.0f}')
    print(f'ok   Z steps reach the driver socket ({counted:.0f} steps for {Z_JOG_MM} mm)')


def check_cut(fixture, fluidnc, thc):
    """A whole pretend cut: the plate waves up and down by 1 mm and the THC board must follow it."""
    fixture.command('zero')
    fluidnc.send('M3 S1000', seconds=10)
    fluidnc.send('G4 P0.4')
    fluidnc.send(f'G1 X{CUT_MM} F{CUT_MM_PER_MIN}')
    fluidnc.send('M62 P0')
    seconds = CUT_MM / CUT_MM_PER_MIN * 60
    start, gaps, torch = time.monotonic(), [], []
    while (now := time.monotonic() - start) < seconds - 1:
        state = fixture.status()
        if not state['arc']:
            fail(f'the arc went out {now:.1f} s into the cut (FluidNC stopped, or a THC fault)')
        if now > SETTLE_S:
            gaps.append(abs(state['gap']))
            torch.append(state['torch'])
        time.sleep(0.1)
    fluidnc.send('M5')
    fluidnc.send('M63 P0')
    fluidnc.wait_idle(15)
    if fixture.status()['trigger']:
        fail('the torch start loop is still closed after the cut')
    # The THC board gives Z back on a raise of more than 8 mm.
    fluidnc.send('$J=G91 Z10 F600')
    fluidnc.wait_idle(15)
    fluidnc.send(f'$J=G91 X-{CUT_MM} F3000')
    fluidnc.wait_idle(30)
    fluidnc.send('$J=G91 Z-10 F600')
    fluidnc.wait_idle(15)
    if thc:
        print(f'     THC board afterwards: {thc.status()}')
    swing = max(torch) - min(torch)
    print(f'     torch moved over {swing:.2f} mm, worst gap error {max(gaps):.2f} mm')
    if swing < 1.0:
        fail('the torch did not follow the plate: height control never took over Z')
    if max(gaps) > MAX_GAP_ERROR_MM:
        fail(f'the gap error reached {max(gaps):.2f} mm; the limit is {MAX_GAP_ERROR_MM} mm')
    print('ok   height control follows the plate through a whole cut')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--fixture', required=True)
    parser.add_argument('--thc')
    parser.add_argument('--fluidnc')
    parser.add_argument('--estop', action='store_true')
    args = parser.parse_args()

    fixture = Fixture(args.fixture)
    thc = Thc(args.thc) if args.thc else None
    check_fixture(fixture)
    if thc:
        check_voltage(fixture, thc)
    if args.fluidnc:
        fluidnc = FluidNC(args.fluidnc)
        fluidnc.send('$X')
        fluidnc.send('G91')
        check_torch(fixture, fluidnc, args.estop)
        check_z(fixture, fluidnc)
        check_cut(fixture, fluidnc, thc)
        fluidnc.send('G90')
    print('All checks passed.')


main()
