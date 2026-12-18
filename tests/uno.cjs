// Optional, host-only integration test. Inputs are compiled Arduino Uno HEX
// images, not bootloader images. No access to serial ports or physical pins.
const avr = require('avr8js');
const assert = require('node:assert/strict');
const fs = require('node:fs');

function simulate(path, seconds) {
  const hz = 16000000;
  const prog = new Uint16Array(16384);
  const bytes = new Uint8Array(prog.buffer);
  for (const line of fs.readFileSync(path, 'utf8').trim().split(/\r?\n/)) {
    const record = Buffer.from(line.slice(1), 'hex');
    assert.equal(record.reduce((a, b) => a + b, 0) % 256, 0);
    if (record[3] === 0) bytes.set(record.subarray(4, -1), record.readUInt16BE(1));
  }
  const cpu = new avr.CPU(prog, 2048);
  new avr.AVRTimer(cpu, avr.timer0Config);
  new avr.AVRIOPort(cpu, avr.portBConfig);
  const latch = new avr.AVRIOPort(cpu, avr.portCConfig);
  const inputs = new avr.AVRIOPort(cpu, avr.portDConfig);
  const spi = new avr.AVRSPI(cpu, avr.spiConfig, hz);
  const uart = new avr.AVRUSART(cpu, avr.usart0Config, hz);
  let output = '', register = 0, transfers = 0;
  uart.onByteTransmit = b => { output += String.fromCharCode(b); };
  spi.onTransfer = b => {
    register = ((register << 8) | b) & 0xffffff;
    ++transfers;
    return 0;
  };
  // Simulate 12 switches via the physical return lines. Every 100 ms
  // cycle all through Down, Up, neither contact, and both contacts.
  const matrix = [[0x8000, 4], [2, 0x1000], [0x4000, 0x2000]];
  const rows = [[1, 4, 5, 8], [2, 3, 6, 7], [10, 11, 9, 12]];
  latch.addListener((value, old) => {
    if (!(value & 4) || (old & 4)) return;
    assert.ok(register === 0 || matrix.flat().includes(register), 'Unexpected output bits');
    [4, 3, 2, 5].forEach((pin, row) => {
      const high = matrix.some(([brown, yellow], group) => {
        const pos = (rows[group][row] + Math.floor(cpu.cycles / (hz / 10))) % 4;
        return (brown === register && (pos === 0 || pos === 3)) ||
               (yellow === register && (pos === 1 || pos === 3));
      });
      inputs.setPin(pin, high);
    });
  });
  while (cpu.cycles < hz * seconds) {
    avr.avrInstruction(cpu);
    cpu.tick();
  }
  console.log(path, {pc: (cpu.pc * 2).toString(16), transfers, bytes: output.length});
  return {output, transfers};
}

const legacy = simulate(process.argv[2], 4);
assert.equal(legacy.output, '');
assert.equal(legacy.transfers, 0);
const {output} = simulate(process.argv[3], 0.9);
const frames = output.split(/(?=SW1: )/).filter(f => f.includes('SW12: '));
assert.ok(frames.length >= 16);
const positions = ['Down', 'Up', 'Left or Right', 'Invalid'];
for (let phase = 0; phase < 4; ++phase) {
  const expected = Array.from({length: 12},
    (_, i) => 'SW' + (i + 1) + ': ' + positions[(i + 1 + phase) % 4] + '\r\n').join('');
  assert.ok(frames.includes(expected), 'Missing expected frame ' + phase);
}
console.log(frames.length, 'reports, all 12 positions and invalid contacts verified in simulation.');
