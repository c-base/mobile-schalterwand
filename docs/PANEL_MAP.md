# Panel inventory and verification · 2026-12-19

## Supervised hardware test · 19 December 2026

The Raspberry Pi drove the physical Uno over USB with temporary [UD1 firmware](UNO.md). Each test finished with a full 32,768-byte readback matching both original backups. The installed legacy sketch remains silent. The new firmware was tested temporarily.

* **Lamps.** The laptop camera confirmed all eight went dark on STOP. The operator and camera initially saw 1, 2, 5 and 6 on. The camera recorded two isolated pulses of front L06 on channel 3, then seven other channels and a complete L01 to L08 sweep using channels 8 through 1. Each 250 ms pulse returned to dark. Lamp commands are software state. There is no electrical lamp feedback.
* **Selectors.** The fast scanner returned conflicts on every selector. A timing capture showed some returns staying high tens of milliseconds after release. Waiting 50 ms between drives and requiring a sustained 20 ms high let the Pi identify every selector individually. The final session received 8,143 complete reports with no parsing errors. One hardware scan takes about 420 ms. Reports every 50 ms repeat the most recent readings.
* **Conflicts.** SW1 (R04), SW3 (R02) and SW11 (R10) intermittently returned Invalid during movement or held positions. Test those again before using them as game triggers. The last all-nine arrangement stayed unchanged for more than a minute. A live browser check received all twelve channels from the Pi.
* **Limits.** The scanner and pulse builds were exercised separately. Continuous lighting, combined play, electrical ratings and long-term stability have not been verified.

| Physical selector | 12 o'clock | 3 o'clock | 6 o'clock | 9 o'clock |
|---|---|---|---|---|
| R01–R03, R09–R12 | Up | Open | Down | Open |
| R04 | Down | Open | Up | Open |
| R05–R08 | Open | Open | Down | Up |

Open is the legacy wire text “Left or Right”. On the middle row it means 12 or 3. Treat it as ambiguous. Motion direction cannot be inferred reliably from a single sample.

## Rear inspection and display map

The [display map](../simulator/static/panel-map.json) uses the player's left as the starting point. The rear view reverses each row independently. In the simulator, open **I/O monitor → Panel map** or **Watch board → Panel map** and choose **Use panel order**. Physical tests confirmed the numbered locations. It grants no output permissions.

| Bank | Front left to right | Facing the rear, left to right | Verified channels from front |
|---|---|---|---|
| Instruments | M01 M02 M03 M04 | M04 M03 M02 M01 | Unwired per owner |
| Upper | R01 R02 R03 R04 | R04 R03 R02 R01 | 4 3 2 1 |
| Lamps | L01 L02 L03 L04 L05 L06 L07 L08 | L08 L07 L06 L05 L04 L03 L02 L01 | 8 7 6 5 4 3 2 1 |
| Middle | R05 R06 R07 R08 | R08 R07 R06 R05 | 8 7 6 5 |
| Lower | R09 R10 R11 R12 | R12 R11 R10 R09 | 12 11 10 9 |

In the owner’s local `reference/wiring.jpg`, upper rear-left labels Y1/Br1/BL4 and Y2/Br2/BL4 correspond to SW1 and SW2 in the source. The middle rear-left contact labels are consistent with SW5 and SW6. SW10 appears near the lower rear-left pair. The owner confirmed four detents and rotation in both directions. The table incorporates the subsequent physical tests. The photo does not establish that the green carrier is the USB controller, that lamp wiring matches the drawing or that the power adapters and drivers are suitable. The speaker housings flank the instruments. The operating stereo path is the Pi's 3.5 mm bcm2835 Headphones output, with USB power. Physical left/right assignment has not been separately confirmed.

After the latest Pi reboot the owner reported **L03, L04 and L07 on** (rear positions 6, 5 and 2). No host lamp commands were issued. The Pi logged the Uno during startup and no later USB reset or disconnect through the 03:03 check. This observation does not identify any register bits.

At 03:06:55 CET the Pi opened the same Uno at 115200 baud, 8N1 for 20 seconds. DTR and RTS read back low. Zero bytes arrived and no host payload was sent. The legacy sketch has no lamp query. The schematic leaves U3's final serial output disconnected (`NoConn ~ 9350 2500`) and shows no individual lamp sensing. Keep the visual observation separate from telemetry. Silence cannot establish which lamps are on.

### Installed program, offline analysis

The Uno backup contains a Schalterwand-style application with a loop counter. Run `node tests/uno_backup.cjs PATH_TO_FLASH_1_BIN` with avr8js on NODE_PATH. This host-only test checks the image digest. With normal simulated startup the application sent nothing. Enabling the timer alone still produced no transfers. Initializing the timer, interrupts and SPI master in emulated memory before global constructors produced `Loop: 0` and SW1–SW12 records with the simulated contacts. The legacy lamp mask reached 0x170F00 (all eight assigned bits at once). This supports an initialization fault and is consistent with the legacy setLed fall-through. No modified image was written to the Uno. Switch reports are distinct from mechanical stops, and the old sketch does not supply lamp feedback.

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

All 12 locations are now mapped. Game roles still require commissioning. No real profile ships. The commissioning command records observed positions in OFF/ON or LOW/BAND/HIGH order. Generated profiles accept complete SW1 through SW12 reports in numeric order and bind to the controller USB serial number. Unknown mapped values abort play. The game never evaluates scenario condition strings.

## Why the Uno might be silent

In the original header the global constructor reads switches before setup. Its first register write calls delay(10) before Arduino initializes the timer. Compiling that source for the Uno and running the image in AVR8js reproduced the stall inside micros(), before any SPI transfers or serial output. This is a plausible cause, not proof of the installed image. The old code also shadows previous-position fields, never updates them in tick(), spends roughly three seconds per full cycle if it runs, and has fall-through in setLed(). No serial command receiver is present.

The separate [optional panel reader](../firmware/panel_reader/panel_reader.ino) initializes SPI first, scans every 5 ms, debounces over 20 ms and reports complete snapshots every 50 ms. It keeps all LED bits at zero and accepts no host commands. **Scanning actively drives the matrix.** The 100 µs settling delay, polarity, circuit isolation and physical behavior have not been verified. Do not install without owner authorization, confirmed wiring and a recoverable controller backup. No installation is part of the Pi setup script.

## Board activity and local audio checks

- **2026-12-19 · Temporary serial diagnostic passed.** With the owner's upload approval, a serial-only sketch printed `UNTER_DRUCK UNO UART OK` every 500 ms at 115200 baud. The Pi received four expected messages from the physical Uno. The test did not drive the panel or scan the switches. The original 13 overwritten pages were restored. The complete 32,768-byte reads before and after matched both archived copies (SHA-256 `03579fd24be76823223931a874cdf9e80a183d4f0bfbd634ae1af24154914062`).
- **Wiring still to verify.** In `pcb/schalterwand.sch` the U3 QA output (pin 15) is labelled `LED_2`, while the R5/D14 branch is labelled `LED2`. These are distinct net names. The drawing shows a 220 Ω resistor and an LED to ground on that branch. It cannot confirm the connection, polarity or safe idle state of the installed assembly. The subsequent supervised pulse on this channel lit front lamp L07.
- **2026-12-19 · Lens colors, facing the panel.** The owner identified L01, L02 and L07 as yellow and L03–L06 and L08 as red. More lamps were lit earlier, then only L05 and L06 were steadily lit. This observation is not live lamp telemetry and does not establish a correspondence with the schematic channel numbers.
- **02:30–02:32 CET · Reset and power cycle.** Opening the port with DTR asserted returned zero bytes in 15 seconds at 115200 baud. DTR read back asserted, but a processor restart was not verified. The owner then power-cycled the hardware and observed all eight lamps off. The Pi logged a USB disconnect at 02:31:00 and the same Uno R3 reappeared at 02:31:39 on `/dev/ttyACM0`. The follow-up check left the port closed. USB enumeration alone does not establish that the sketch started or that the lamps have power.
- **Lamp observation.** The owner confirmed that lamps 5 and 6 from the left stayed continuously lit during passive monitoring. Neither blinked. These are physical positions L05 and L06. No host lamp commands were sent. This early observation did not establish startup behavior. The original source has no USB command receiver and `setLed` falls through multiple cases. The drawing marks U3 at (9350, 2000) with both `LED_1` and `NoConn`. Do not infer the physical position from that name.
- The standalone `firmware/lamp_probe` now targets the legacy `LED_2` channel (R3 bit 0, U3 QA) because of the conflicting `LED_1` marking. The location on the physical panel is unknown. The AVR8js test confirmed no latch at startup, rejection of malformed and unrelated requests, and one 250 ms pulse between two zero writes. This clears every register and can extinguish previously lit lamps. Do not deploy until the actual output, polarity, safe zero state, isolated drivers, owner authorization and recoverable firmware backup are confirmed.
- Two read-only 32 KiB Uno flash reads matched on the Pi and the development PC. The last 512 bytes matched the stock Uno bootloader. The installed application differs from the local legacy build. Running the backup in AVR8js produced zero serial bytes and zero SPI transfers in four simulated seconds. The sampled program counter was inside the timer-reading code at address 0x027e.

- **2026-12-19 · Speaker check passed.** The new Raspberry Pi OS 64-bit Desktop card (Trixie, 2026-12-18 release) started a local desktop session and the PipeWire, pipewire-pulse and WirePlumber services automatically. The operator selected **80%** in PipeWire for a quiet room. At that setting the ALSA Headphones mixer reported **95% (−1.81 dB)**. The two percentage scales differ. Verify the default output is `bcm2835 Headphones` before using `wpctl set-volume @DEFAULT_AUDIO_SINK@ 0.80` to restore this level.
- The operator heard the longer, louder stereo test and confirmed ERIKA sounded good after playback through PipeWire and direct ALSA. The voice probe used a level-adjusted 48 kHz stereo copy of the cached `audio_test` clip. Check the actual game mix separately before deployment. The simulator master volume is independent of the Pi system volume.

- In the live Pi session the Uno enumerated on `/dev/ttyACM0` with serial access. Watch board opened the port at 115200 baud. Five consecutive ten-second status updates showed zero bytes while the operator tested switches. The monitor subsequently stopped when browser polling ceased. The empty stream rules out a parser rejection during that interval. The installed firmware remains unidentified.
- The repeat on the new Trixie card also received zero bytes across 100 seconds at 115200 baud, including the operator's switch test. The kernel identified the Uno as 2341:0043 on `/dev/ttyACM0`. One process had the port open, USB power management reported active, and no USB disconnects or undervoltage events were reported. The USB interface enumerates, but the application has yet to send a readable switch report.

- The source test suite passed 50 tests. Chromium exercised individual and simultaneous changes, invalid readings, location swaps and return to the original virtual settings using simulated serial data. The portable simulator passed the virtual mission and controls test. The temporary Pi package loaded under Linux. Actual switch movement remains unverified.
- On the replacement Pi, the local Wayland desktop session for `alien` was active through `lightdm-autologin`. PipeWire started one second after local login. PipeWire, pipewire-pulse and WirePlumber were active. The user service manager independently reported the same bcm2835 analog default output. Earlier direct ALSA playback bypassed the desktop server. The checks do not confirm a signal at the jack.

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
