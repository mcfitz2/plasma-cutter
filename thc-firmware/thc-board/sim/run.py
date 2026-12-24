"""Boots the real THC board firmware on Espressif's ESP32 emulator.

Checks the console, readings over the serial link, saved settings and the
watchdog. The emulator has no pulse counters and no way to move the input pins,
so cuts are tested in height-control/tests instead.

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
ELF = HERE / 'target/xtensa-esp32-none-elf/release/thc-board'

# The fuses of an ESP32 v3.0. esp-hal does not support older chips.
FUSES = bytearray(124)
FUSES[13] = 0x80
FUSES[22] = 0x10


def crc8(data):
    crc = 0xFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ 0x2F if crc & 0x80 else crc << 1) & 0xFF
    return crc


def frame(sequence, volts):
    head = bytes([0xA0 | sequence & 3]) + round(volts * 100).to_bytes(2, 'big')
    return head + bytes([crc8(head)])


class Board:
    def __init__(self, qemu, image, fuses):
        ports = []
        for _ in range(2):
            server = socket.create_server(('127.0.0.1', 0))
            ports.append(server)
        serial = [a for s in ports for a in ('-serial', f'tcp:127.0.0.1:{s.getsockname()[1]}')]
        self.process = subprocess.Popen(
            [qemu, '-nographic', '-monitor', 'none', '-machine', 'esp32',
             '-drive', f'file={image},if=mtd,format=raw',
             '-drive', f'file={fuses},if=none,format=raw,id=efuse',
             '-global', 'driver=nvram.esp32.efuse,property=drive,value=efuse', *serial])
        atexit.register(self.process.kill)
        for server in ports:
            server.settimeout(10)
        self.usb, self.link = (s.accept()[0] for s in ports)
        for server in ports:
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

    def close(self):
        self.process.kill()
        self.process.wait()
        self.usb.close()
        self.link.close()


def main():
    qemu = sys.argv[1]
    with tempfile.TemporaryDirectory() as folder:
        image = pathlib.Path(folder) / 'flash.bin'
        fuses = pathlib.Path(folder) / 'fuses.bin'
        fuses.write_bytes(FUSES)
        subprocess.run(['espflash', 'save-image', '--chip', 'esp32', '--merge', '--flash-size', '4mb',
                        '--partition-table', HERE / 'partitions.csv', ELF, image], check=True, stdout=subprocess.DEVNULL)

        board = Board(qemu, image, fuses)
        board.wait_for('THC board .* Type help')
        board.wait_for('No saved settings')
        board.wait_for('PassThrough')
        print('ok   starts and leaves Z to FluidNC')

        board.type('status')
        board.wait_for('no readings')
        for i in range(400):
            board.link.sendall(frame(i, 123.4))
            time.sleep(0.005)
            if i == 300:
                board.type('status')
        board.wait_for(r'PassThrough \| 123\.4 V')
        print('ok   receives the arc voltage')
        time.sleep(0.5)
        board.type('status')
        board.wait_for('no readings')
        print('ok   notices when the readings stop')

        board.type('set gain 99')
        board.wait_for('value out of range')
        board.type('nonsense')
        board.wait_for('Not understood')
        board.type('set gain 0.5')
        board.wait_for('OK')
        board.type('save')
        board.wait_for(r'Saved\.')
        # A save must not trip the watchdog.
        board.type('status')
        board.wait_for('PassThrough')
        board.close()

        board = Board(qemu, image, fuses)
        board.wait_for('Type help')
        board.wait_for('PassThrough')
        board.type('show')
        board.wait_for(r'gain +0\.5 ')
        assert 'No saved settings' not in board.text
        print('ok   keeps saved settings after a restart')
        time.sleep(3)
        board.type('status')
        board.wait_for('PassThrough')
        assert 'Type help' not in board.text, 'restarted by itself'
        print('ok   runs on without restarting')
        board.close()


main()
