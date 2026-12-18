# Panel inventory and verification · 2026-12-18

## Physical discovery

- The owner confirmed 12 wired rotary selectors, eight wired lamps, two speaker grilles at the outer ends of the top row and four unwired instrument windows. The SVG supplied by the owner establishes component locations. R01–R12 and L01–L08 are simulator addresses. No physical selector order, contact count, lamp protocol or dimmer behavior is inferred.

- Windows and Arduino CLI identified an Arduino Uno at COM5, USB 2341:0043. See [Arduino board definitions](https://raw.githubusercontent.com/arduino/ArduinoCore-avr/master/boards.txt) and [Uno USB serial and automatic reset](https://store.arduino.cc/products/arduino-uno-rev3). COM3 and COM4 were Bluetooth ports and were left alone.
- With RTS and DTR requested off, two independent receive-only checks at 115200 baud, 8N1, lasting 14 and 220 seconds, each received **zero bytes**. No physical switch movement was confirmed. No host serial payloads, lamp commands, raw flash reads, EEPROM reads or uploads were performed. The identity of the installed sketch remains unknown.
- The owner identified a USB-A power lead and a 3.5 mm stereo cable. The Pi lists `bcm2835 Headphones` on ALSA card 2, device 0. The game enumerated this as output **0** on the installation boot. Always check the name before playback. The speakers have no USB audio interface.
- The Pi 4 microSD has a verified full-disk backup on the development PC. Its boot partition contains the verified 102-file game bundle in `unter-druck/`. The Pi's SSH host key matched the backup. The hostname was changed to `unter-druck` to avoid a collision with another Pi.
- Raspberry Pi 4 Model B Rev 1.1 detected the Uno R3 (2341:0043) at `/dev/ttyACM0`. The operator belongs to both `dialout` and `audio`. The game was verified in `~/unter-druck`. Setup completed both speech preparations, unit tests and the scripted demo on the Pi. The demo reached WIN at simulated T+110s and reset to IDLE. No hardware controls or speakers were used for this demo.
- The starting files are archived on the development machine in `%LOCALAPPDATA%\UnterDruck\backups\before-game-20261218-200705.zip`. SHA-256 `4CDC3227BE54AC58454FF77240914BFF3E880F42424163D1FE3E621F3A3F6067`. This backup covers source and design files only. The original C++ is preserved in `firmware/schalterwand-firmware`.

## What the repository documents

The KiCad schematic names an Uno, 3 × 74HC595, a switch matrix, eight LEDs and a Raspberry Pi connector. The board layout file is a dummy. The game uses USB, with no direct GPIO, inferred voltage, meter drive or Pi header wiring. These are source identifiers, not physical coordinates.

| Return | Arduino input in old source | Yellow/brown pair 1 | Pair 2 | Pair 3 |
|---|---|---|---|---|
| BL1 | D2 | SW5 | SW6 | SW9 |
| BL2 | D5 | SW8 | SW7 | SW12 |
| BL3 | D3 | SW4 | SW3 | SW11 |
| BL4 | D4 | SW1 | SW2 | SW10 |

The original SPI driver latches via A2. Brown contact reads Down, yellow reads Up, neither reads Left or Right. The old code treats both active as Down. The optional reader reports Invalid instead. A disconnected contact can look like a horizontal position. No software check can distinguish these on the documented interface. Verify physical travel and repeatability before assigning roles.

All 12 physical locations, detents and roles remain unverified. No real profile ships. The commissioning command records observed positions in OFF/ON or LOW/BAND/HIGH order. Generated profiles accept complete SW1 through SW12 reports in numeric order and bind to the controller USB serial number. Unknown mapped values abort play. The game never evaluates scenario condition strings.

## Why the Uno might be silent

In the original header the global constructor reads switches before setup. Its first register write calls delay(10) before Arduino initializes the timer. Compiling that source for the Uno and running the image in AVR8js reproduced the stall inside micros(), before any SPI transfers or serial output. This is a plausible cause, not proof of the installed image. The old code also shadows previous-position fields, never updates them in tick(), spends roughly three seconds per full cycle if it runs, and has fall-through in setLed(). No serial command receiver is present.

The separate [optional panel reader](../firmware/panel_reader/panel_reader.ino) initializes SPI first, scans every 5 ms, debounces over 20 ms and reports complete snapshots every 50 ms. It keeps all LED bits at zero and accepts no host commands. **Scanning actively drives the matrix.** The 100 µs settling delay, polarity, circuit isolation and physical behavior have not been verified. Do not install without owner authorization, confirmed wiring and a recoverable controller backup. No installation is part of the Pi setup script.

## Test record · v0.2.0

- 47 automated tests passed on Windows. The source simulator and portable executable both passed the headless Chromium exercise. It verifies all 26 components, control editing, mute and volume persistence, separate audio channels, a complete remapped run to WIN and reset, and desktop and mobile layouts. Reproduce with `python -m unittest discover` and optionally `python -m tests.browser_panel` with Playwright and its Chromium browser installed. Browser playback used a muted test sink.
- Tests of the supervised input bridge used simulated serial frames only. Real controller input and lamp output remain unverified. The Pi installation is still v0.1.1.
- The speakers worked from the laptop with USB power remaining on the Pi. On the Pi the ALSA Headphones card was unmuted, analog was the default route, and the playback pointer advanced while playing 48 kHz stereo tones directly to the device. No sound was heard even at a temporary PCM setting of −6 dB. The prior −19.88 dB setting was restored and verified. These checks do not establish an electrical signal at the jack.
- A second Pi 4 Model B Rev 1.1 booted the same microSD. It also detected the Uno and exposed the onboard jack through `snd_bcm2835`. Direct ALSA and native PipeWire playback completed silently. A one-boot comparison verified `audio_pwm_mode=1` instead of the original reported value 514. The operator still heard no tones. The ERIKA test completed without a confirmed audible result. The temporary file was removed and the original boot configuration matched its backup. The next normal boot uses the original settings.

## Test record · v0.1.1

- On the Pi 4, all 33 tests passed and the development PC resolved `unter-druck.local` to the verified Pi. The Uno returned zero bytes in a 30-second receive-only test at 115200 baud. The headphone PCM control was on at 78% (-19.88 dB). The game completed a 0.06 gain voice test, but the operator heard nothing. The speaker route remains unconfirmed. Keep autostart disabled until the speaker and panel checks pass.
- Added optional startup after a confirmed soundcheck and commissioning. Three additional tests cover audio device renumbering, missing or ambiguous outputs and device checks without playback or serial access. All 27 tests passed under Ubuntu x86-64 on WSL. The systemd unit passed `systemd-analyze verify`. The start script ran with a Linux pseudo-terminal, simulated USB identity, synthetic 20 Hz switch reports and a silent ALSA output. The host entered orientation on START and exited on disconnection. Boot on the actual Pi and audible output remain untested.

## Test record · v0.1.0

- 24 Python tests passed on the development host. Coverage includes three successive rounds, deadline precedence, low power, excessive trim, invalid positions, held controls, rapid duplicates, profile creation, dropped reports, reconnect state, both host modes through fake serial streams, speech queue, level handling and mute.
- Scripted demo results including idle and briefing time were standard WIN at 110 s, reduced WIN at 96 s and no-action FAIL at 150 s. All returned to IDLE. English eSpeak NG generated 58 clips per mode. Effects are synthesized locally. The standard WAV preview lasts 143 seconds and peaks at about −15.3 dBFS.
- Arduino CLI 1.6.1, AVR core 1.8.8. Original build 5,974 bytes flash and 382 bytes globals. Reader build 3,170 bytes flash and 285 bytes globals. AVR8js 0.21.1 emitted zero application bytes in 4 simulated seconds for the original, then 17 full reader reports in 0.9 simulated seconds. All 12 simulated inputs cycled through the three positions and invalid state. The test checks the register masks for unexpected lamp bits.

Reproduce the optional emulator comparison from the repository root with Node and Arduino CLI installed. No upload is involved.

```sh
arduino-cli compile --fqbn arduino:avr:uno --output-dir dist/old firmware/schalterwand-firmware
arduino-cli compile --fqbn arduino:avr:uno --output-dir dist/reader firmware/panel_reader
npm install --prefix dist/sim --ignore-scripts avr8js@0.21.1
NODE_PATH="$PWD/dist/sim/node_modules" node tests/uno.cjs dist/old/schalterwand-firmware.ino.hex dist/reader/panel_reader.ino.hex
```

Before public use verify each assigned switch at rest and through every detent, the speaker route, room levels, mute and stop, and physical input-to-cue latency. Run three full cycles including failure, a mid-round USB unplug and a deliberate restart with START held. A supervising operator should observe novice players and adjust labels or cues. Never use autonomous legacy lamp patterns as mission guidance.
