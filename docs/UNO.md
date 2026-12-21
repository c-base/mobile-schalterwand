# UD1 · Arduino Uno R3 and Raspberry Pi

The [Uno sketch](../firmware/unter_druck/unter_druck.ino) uses the original A2 latch, SPI order R3 → R2 → R1 and four BL inputs. It waits until setup to initialize hardware. The [measured map](../simulator/static/panel-map.json) and [test record](PANEL_MAP.md) cover this particular panel. No serial command enables extra channels or scanning.

## What ran on the panel

The two files in the local release are separate Uno application images. Neither contains a bootloader. They were tested temporarily and the full original flash was restored afterward.

| File | Tested behavior | SHA-256 |
|---|---|---|
| UD1-switches-tested.hex | 12 physical selectors, lamp bits zero | `4e0a89dda3456104de0c051bf746fa5d996dea9027c8b144613b0cf3c3ba2342` |
| UD1-pulses-tested.hex | One supervised 250 ms lamp pulse at a time, no scanning | `723d08d9ac1d70ae7ef8a8bcc1cf44b6c2f47763cea6a6992530e55cfa603075` |

The pulse image predates the scanner timing change. A fresh build of the combined modes has only been compiled. Rebuilds can differ from the tested files. The legacy program does not implement UD1. Keep the original backup and verify the USB identity before any authorized installation.

## Build without uploading

Use the Arduino AVR core with the Arduino CLI. The stock build only listens and reports status. It never latches outputs or scans the matrix. The second command selects scanning. The third selects supervised lamp pulses on this panel.

```sh
arduino-cli compile --fqbn arduino:avr:uno --output-dir dist/passive firmware/unter_druck
arduino-cli compile --fqbn arduino:avr:uno --build-property "compiler.cpp.extra_flags=-DUD_SCAN=1" --output-dir dist/scan firmware/unter_druck
arduino-cli compile --fqbn arduino:avr:uno --build-property "compiler.cpp.extra_flags=-DUD_CHANNELS=255" --output-dir dist/pulses firmware/unter_druck
```

UD_CHANNELS is an eight-bit allowlist in controller order. Bit 0 enables channel 1, the far right lamp. UD_SCAN drives one matrix line at a time. It holds each drive for 20 ms after 50 ms at rest. The BL inputs stay high impedance. The software accepts only a high sustained across the sample window. The full cycle is about 420 ms. Do not equate repeated USB frames with independent scans. UD_TIMING is a service-only diagnostic that replaces reporting with timing traces.

UD_RUN enables steady and slow blinking commands on allowed channels. It requires separate verification of power, driver ratings and simultaneous loads before use. The normal pulse build rejects ON and BLINK. No hardware brightness or instrument output is implemented.

## Pi console

Use Python 3 and pyserial from the project root on the Pi. Close other serial monitors first. The client matches the exact USB serial and waits for a UD1 status before transmitting anything. Opening the port can reset the Uno.

```sh
python3 -m hardware.lamps --serial USB_SERIAL
python3 -m hardware.lamps --serial USB_SERIAL --bench
```

The first command reads status. The bench console accepts FRONT 1 through FRONT 8, SWEEP for the camera-verified left-to-right sequence, PULSE 1 through PULSE 8 for raw channels, STATUS, STOP and QUIT. Ctrl+C interrupts a sweep. After an output request the console sends STOP before closing where possible. If communication fails, verify idle visually. Loss of power or a reset can leave unknown register states.

Use Watch board separately for receive-only diagnostics. Only one program should own the port. The game host has no automatic lamp output enabled.

## Wire protocol

115200 baud, 8N1, ASCII. Commands end in LF only. Replies use CRLF. Wait for a complete status before sending a request. Send one command at a time and wait for its acknowledgement and status. No blind retries.

| Host command | Interpretation |
|---|---|
| `UD1 STATUS` | Read commanded lamp states, scanner flag and raw BL inputs |
| `UD1 STOP` | Clear lamps, initializing the bus if enabled. Scanning continues when configured |
| `UD1 PULSE 8` | Pulse front lamp L01 for 250 ms. Start spacing is at least 1.5 s |
| `UD1 OFF 8` | Cancel one channel |
| `UD1 ON 8`, `UD1 BLINK 8` | Run mode only. Refresh within 2.5 s or the channel expires. Blink alternates every 800 ms |

The controller sends `UD1 OK STATUS`, `UD1 OK STOP`, or a channel and mode such as `UD1 OK 8 P`. Errors are SYNTAX, RATE, BUSY or LOCKED. A status such as `UD1 STATE 0000000P 0 0000` lists channels 1 through 8 in order, followed by scanning enabled (0 or 1) and instantaneous BL1–BL4 levels. The symbols are disabled (-), uninitialized (?), off (0), on (1), pulse (P) and blink (B). This is command state. Only the camera or a person can confirm illumination.

The scanner sends SW1 through SW12 as complete snapshots compatible with the legacy reader. Preserve the raw contact names in game profiles. The simulator translates them to clock positions using the map. A conflict remains Invalid. Two clock positions sharing a reading cannot safely be treated as different game inputs.
