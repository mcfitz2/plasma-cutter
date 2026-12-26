"""Boots the real fake cutter firmware on Espressif's ESP32 emulator.

Checks the console and the commands the laptop test script uses. The emulator
has no pulse counters and no way to move the input pins, so whole pretend cuts
are tested in cutter-model/tests instead.

    python3 sim/run.py path/to/qemu-system-xtensa
"""
import atexit
import pathlib
import re
import socket
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent.parent
ELF = HERE / 'target/xtensa-esp32-none-elf/release/fake-cutter'

# The fuses of an ESP32 v3.0. esp-hal does not support older chips.
FUSES = bytearray(124)
FUSES[13] = 0x80
FUSES[22] = 0x10


class Board:
    def __init__(self, qemu, image, fuses):
        server = socket.create_server(('127.0.0.1', 0))
        self.process = subprocess.Popen(
            [qemu, '-nographic', '-monitor', 'none', '-machine', 'esp32',
             '-drive', f'file={image},if=mtd,format=raw',
             '-drive', f'file={fuses},if=none,format=raw,id=efuse',
             '-global', 'driver=nvram.esp32.efuse,property=drive,value=efuse',
             '-serial', f'tcp:127.0.0.1:{server.getsockname()[1]}'])
        atexit.register(self.process.kill)
        server.settimeout(10)
        self.usb = server.accept()[0]
        server.close()
        self.text = ''

    def wait_for(self, pattern, seconds=15):
        """Waits for text on the console and removes it and all before it."""
        end = time.monotonic() + seconds
        while not (match := re.search(pattern, self.text)):
            self.usb.settimeout(max(0.01, end - time.monotonic()))
            try:
                self.text += self.usb.recv(4096).decode('latin-1')
            except TimeoutError:
                sys.exit(f'FAILED: no {pattern!r} in:\n{self.text}')
        self.text = self.text[match.end():]
        return match

    def type(self, line):
        self.usb.sendall(line.encode() + b'\r')


def main():
    qemu = sys.argv[1]
    with tempfile.TemporaryDirectory() as folder:
        image = pathlib.Path(folder) / 'flash.bin'
        fuses = pathlib.Path(folder) / 'fuses.bin'
        fuses.write_bytes(FUSES)
        subprocess.run(['espflash', 'save-image', '--chip', 'esp32', '--merge', '--flash-size', '4mb', ELF, image],
                       check=True, stdout=subprocess.DEVNULL)

        board = Board(qemu, image, fuses)
        board.wait_for('Fake cutter .* Type help')
        board.type('status')
        board.wait_for(r't=\d+ mode=auto trigger=[01] arc=[01] volts=\d+\.\d z=-?\d+ torch=\S+ plate=\S+ gap=\S+ enc=-?\d+\r\n')
        print('ok   starts and reports its state')

        board.type('volts 123.4')
        board.wait_for('OK')
        board.type('arc on')
        board.wait_for('OK')
        board.type('status')
        board.wait_for(r'mode=hand trigger=[01] arc=1 volts=123\.4 ')
        board.type('arc off')
        board.wait_for('OK')
        board.type('status')
        board.wait_for(r'mode=hand trigger=[01] arc=0 volts=123\.4 ')
        board.type('auto')
        board.wait_for('OK')
        board.type('status')
        board.wait_for('mode=auto')
        print('ok   the console can take over and give back')

        board.type('set warp 99')
        board.wait_for('value out of range')
        board.type('nonsense')
        board.wait_for('Not understood')
        board.type('set warp 0.25')
        board.wait_for('OK')
        board.type('show')
        board.wait_for(r'warp +0\.25 ')
        print('ok   settings change and bad lines are refused')

        board.type('watch')
        first = int(board.wait_for(r't=(\d+) ').group(1))
        for _ in range(20):
            last = int(board.wait_for(r't=(\d+) ').group(1))
        assert 1500 < last - first < 3000, f'20 reports took {last - first} ms'
        board.type('watch')
        time.sleep(3)
        board.type('status')
        board.wait_for('mode=auto')
        assert 'Type help' not in board.text, 'restarted by itself'
        print('ok   reports 10 times a second and runs on without restarting')
        board.process.kill()


main()
