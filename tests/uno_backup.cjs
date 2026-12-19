// Host-only experiment on a copy of the owner's Uno image. No device I/O.
// Run with the same avr8js installation as tests/uno.cjs.
const avr = require("avr8js");
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const flash = require("node:fs").readFileSync(process.argv[2]);
// The startup instruction address below is specific to this exact backup.
assert.equal(crypto.createHash("sha256").update(flash).digest("hex"),
  "03579fd24be76823223931a874cdf9e80a183d4f0bfbd634ae1af24154914062");

function run(timer, master, seconds) {
  const hz = 16e6;
  const program = new Uint16Array(16384);
  new Uint8Array(program.buffer).set(flash);
  const cpu = new avr.CPU(program, 2048);
  new avr.AVRTimer(cpu, avr.timer0Config);
  new avr.AVRIOPort(cpu, avr.portBConfig);
  const latch = new avr.AVRIOPort(cpu, avr.portCConfig);
  const inputs = new avr.AVRIOPort(cpu, avr.portDConfig);
  const spi = new avr.AVRSPI(cpu, avr.spiConfig, hz);
  const uart = new avr.AVRUSART(cpu, avr.usart0Config, hz);
  let output = "", transfers = 0, reg = 0, entered = false;
  const lamps = [];
  uart.onByteTransmit = b => { output += String.fromCharCode(b); };
  spi.onTransfer = b => {
    reg = ((reg << 8) | b) & 0xffffff;
    transfers++;
    return 0;
  };
  latch.addListener((value, old) => {
    if (!(value & 4) || (old & 4)) return;
    const mask = reg & 0x170f00;
    if (lamps.at(-1) !== mask) lamps.push(mask);
    // Model all twelve switches at Up with the original Y1..Y3 bits.
    for (const pin of [2, 3, 4, 5]) inputs.setPin(pin, !!(reg & 0x3004));
  });
  while (cpu.cycles < hz * seconds) {
    if (!entered && cpu.pc === 0xfc / 2) {
      entered = true;
      if (timer) {
        cpu.writeData(avr.timer0Config.TCCRB, 3);
        cpu.writeData(avr.timer0Config.TIMSK, 1);
        cpu.writeData(0x5f, 0x80);
      }
      if (master) cpu.writeData(0x4c, 0x50);
    }
    avr.avrInstruction(cpu);
    cpu.tick();
  }
  assert.ok(entered);
  console.log({timer, master, seconds, transfers, bytes: output.length,
    lamps: lamps.map(v => v.toString(16)), firstLines: output.split("\r\n").slice(0, 3)});
  return {output, transfers, lamps};
}

for (const timer of [false, true]) {
  const silent = run(timer, false, 4);
  assert.equal(silent.transfers, 0);
  assert.equal(silent.output, "");
}
const active = run(true, true, 10);
assert.match(active.output, /Loop: 0\r\n/);
for (let i = 1; i <= 12; ++i) assert.ok(active.output.includes("SW" + i + ": Up\r\n"));
assert.ok(active.lamps.includes(0x170f00), "Expected all eight legacy lamp bits together");
