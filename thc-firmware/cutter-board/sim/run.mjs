// Runs the real cutter board firmware on an emulated RP2040, sets the ADC input
// and checks the bytes that leave the UART. It decodes the frames on its own, so
// a mistake shared by the Rust encoder and decoder still shows up here.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ConsoleLogger, LogLevel, Simulator } from 'rp2040js';

const ELF = new URL('../target/thumbv6m-none-eabi/release/cutter-board', import.meta.url);
const FLASH = 0x10000000;
const VECTORS = FLASH + 0x100; // after the second-stage bootloader

function loadElf(mcu, elf) {
  const headers = elf.readUInt32LE(28);
  const size = elf.readUInt16LE(42);
  for (let i = 0; i < elf.readUInt16LE(44); i++) {
    const at = headers + i * size;
    const [type, offset, , physical, length] = [0, 4, 8, 12, 16].map((o) => elf.readUInt32LE(at + o));
    if (type === 1 && length > 0 && physical >= FLASH) {
      mcu.flash.set(elf.subarray(offset, offset + length), physical - FLASH);
    }
  }
}

function crc8(bytes) {
  let crc = 0xff;
  for (const byte of bytes) {
    crc ^= byte;
    for (let i = 0; i < 8; i++) crc = crc & 0x80 ? ((crc << 1) ^ 0x2f) & 0xff : (crc << 1) & 0xff;
  }
  return crc;
}

const sim = new Simulator();
const mcu = sim.rp2040;
mcu.logger = new ConsoleLogger(LogLevel.Error);
loadElf(mcu, readFileSync(ELF));
mcu.core.VTOR = VECTORS;
mcu.core.SP = mcu.flashView.getUint32(VECTORS - FLASH, true);
mcu.core.PC = mcu.flashView.getUint32(VECTORS - FLASH + 4, true) & ~1;

// A real chip restarts here. The emulator can't, so the run ends instead.
class WatchdogReset extends Error {}
mcu.peripherals[0x40058].onWatchdogTrigger = () => {
  throw new WatchdogReset('the watchdog restarted the Pico');
};

const bytes = [];
mcu.uart[0].onByte = (value) => bytes.push({ value, ms: sim.clock.nanos / 1e6 });

function run(ms) {
  const end = sim.clock.nanos + ms * 1e6;
  while (sim.clock.nanos < end) {
    if (mcu.core.waiting) {
      // Asleep: jump to the next event, or to the end if nothing is due.
      const left = end - sim.clock.nanos;
      sim.clock.tick(sim.clock.nextAlarm ? Math.min(sim.clock.nanosToNextAlarm, left) : left);
    } else sim.clock.tick(mcu.core.executeInstruction() * 8); // 125 MHz
  }
}

function framesFor(code, ms) {
  mcu.adc.channelValues[0] = code;
  run(20); // let the old value drain
  bytes.length = 0;
  run(ms);
  const found = [];
  for (let i = 0; i + 4 <= bytes.length; ) {
    const [head, high, low, crc] = bytes.slice(i, i + 4).map((b) => b.value);
    if (head >> 4 === 0xa && crc8([head, high, low]) === crc) {
      found.push({ status: (head >> 2) & 3, seq: head & 3, volts: ((high << 8) | low) / 100, ms: bytes[i].ms });
      i += 4;
    } else {
      assert.equal(found.length, 0, 'bad bytes in the middle of the stream');
      i += 1;
    }
  }
  return found;
}

for (const [code, status] of [[0, 0], [1000, 0], [1536, 0], [3028, 0], [4095, 1]]) {
  const frames = framesFor(code, 500);
  const expected = (code / 4096) * 3.3 * (1_008_200 / 8_200);
  const period = (frames.at(-1).ms - frames[0].ms) / (frames.length - 1);
  console.log(`ADC ${code}: ${frames.length} frames, ${frames[0].volts} V, status ${frames[0].status}, every ${period.toFixed(3)} ms`);
  assert.ok(Math.abs(period - 5) < 0.02, 'frames must start every 5 ms');
  frames.forEach((frame, i) => {
    assert.ok(Math.abs(frame.volts - expected) < 0.01, `${frame.volts} V, expected ${expected}`);
    assert.equal(frame.status, status);
    if (i > 0) assert.equal(frame.seq, (frames[i - 1].seq + 1) & 3, 'a frame went missing');
  });
}

assert.equal(Math.round(mcu.uart[0].baudRate / 100), 96, 'link must run at 9600 baud');
assert.equal((mcu.gpio[0].padValue >> 4) & 3, 3, 'optocoupler pin must be set to 12 mA');
assert.equal(mcu.gpio[23].outputValue, true, 'GPIO23 must hold the supply in low-ripple mode');

const normalRead = mcu.adc.onADCRead;
mcu.adc.onADCRead = () => sim.clock.createAlarm(() => mcu.adc.completeADCRead(2000, true)).schedule(2000);
const faults = framesFor(0, 100);
assert.ok(faults.length >= 19 && faults.every((f) => f.status === 2 && f.volts === 0), 'ADC faults must be reported');
console.log(`ADC conversion errors: ${faults.length} frames, all marked as faults`);

mcu.adc.onADCRead = normalRead;
assert.ok(framesFor(1000, 100).every((f) => f.status === 0), 'must recover once the ADC works again');
console.log('ADC working again: readings are valid');

mcu.adc.onADCRead = () => {}; // the conversion never finishes
run(10); // a frame already on its way may still go out
bytes.length = 0;
const stuckAt = sim.clock.nanos;
assert.throws(() => run(150), WatchdogReset, 'a stuck ADC must trip the watchdog');
assert.equal(bytes.length, 0, 'a stuck ADC must not repeat an old reading');
console.log(`ADC stuck: line goes silent, watchdog fires within ${Math.ceil((sim.clock.nanos - stuckAt) / 1e6 + 10)} ms`);
