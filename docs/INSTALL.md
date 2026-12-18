# Blackout · Raspberry Pi operator guide

Run the Python game on the Raspberry Pi 4. Connect the Uno to the Pi over USB serial. The speakers use USB-A for power and a separate 3.5 mm cable for sound. Plug that cable into the Pi 4's stereo audio jack. The Pi needs no GPIO connection, cloud account, monitor or network during play. Setup uses a terminal and package downloads. No installer step flashes the Uno.

## First run

Copy the project or extract the release ZIP into a writable directory on Raspberry Pi OS. From that directory, as your normal operator user, run

```sh
sudo apt update
sudo apt install python3-venv python3-numpy python3-cffi python3-serial libportaudio2 espeak-ng
sh deploy/setup-pi.sh
. .venv/bin/activate
```

Setup creates a [Python virtual environment](https://www.raspberrypi.com/documentation/computers/os.html#use-python-on-a-raspberry-pi), renders both English voice sets, runs tests and lists devices. It opens no serial port and plays no audio. On subsequent boots just activate the environment. If USB serial access is denied, check that the operator has access to the device's group, normally `dialout`. Avoid running the game as root.

For Windows development use `py -m venv .venv`, then `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. Put eSpeak NG on PATH for audio. Substitute `.\.venv\Scripts\python.exe` for `python` below.

## Try it without the panel

- `python app.py demo` runs an accelerated scripted rescue. Add `--fail` for containment loss or `--reduced` for three switches. No audio device is opened. Add `--wav round.wav` to render a new file.
- `python app.py mock` uses latching keys. Toggle S for START, R for RESERVE BUS, I for DRIVE ISOLATE, V for VERIFY. Use 1, 2 and 3 for LOW, BAND and HIGH. The mission only accepts a fresh VERIFY when ERIKA asks. At the end toggle the controls back off and set trim to 1.
- `python -m unittest discover -v` runs offline checks. The audio tests need NumPy and eSpeak NG for full coverage.

## Check the audio

Turn the speaker volume down and run `python app.py devices`. Look for the Pi's analogue output, often labeled **Headphones**. The speakers themselves won't appear as a USB audio device. Replace N below with the analogue output number shown on this boot. With owner consent, run the soundcheck and listen for “Kassandra. Engineering audio check.” Confirm that it comes from the panel speakers before starting the keyboard game.

```sh
python app.py soundcheck --device N
python app.py mock --device N --gain 0.06
```

Confirm intelligibility and volume in the room. The software ceiling is 0.20 of full scale. A software setting cannot establish room volume. Gain defaults to 0.06 for the check and 0.12 for play. No system volume changes are made. In a terminal, M toggles mute, Q or Ctrl+C stops. No physical stop button is mapped.

## Commission the live switches

Only proceed with an owner-confirmed isolated low-voltage panel, secure on its casters, disconnected from any machinery. Opening an Uno serial port may restart its existing firmware. The host requests DTR and RTS off, and sends no application bytes.

1. Run `python app.py monitor --seconds 30`. A single matching Uno is selected automatically. If necessary add `--port /dev/ttyACM0` or `--port COM5` to select the correct enumerated port. The monitor prints changes and occasional SW1 reports. If there are no reports, see [the hardware notes](PANEL_MAP.md). A change-only protocol cannot supply the fresh snapshots required here.
2. Select latching controls. Use `python app.py commission --confirm-isolated` for five roles, or add `--reduced` for three. Leave all switches still until prompted. Start at OFF and LOW. Type a physical label/location for each role, move one control, hold it for two reports, then return it as prompted. The trim control needs three **distinct** raw positions. Left and right share one code. Choose two-position latches for binary roles.
3. Review the observed map, type SAVE and fill in the [removable labels](crew.html). The private `config/panel_profile.json` stores the Uno serial number, physical locations and ordered positions. If commissioning on the laptop, copy that file separately to the Pi. It is intentionally excluded from Git and the generic release. Preserve the old file before remapping.
4. Start `python app.py play --device N --gain 0.06`. Wait for two matching reports and ERIKA's ready message. Only labeled switches matter. Follow START, RESERVE BUS, DRIVE ISOLATE, THERMAL TRIM and VERIFY. In reduced mode trim and verification are automatic. Use START alone at the beginning. Keep other switches still when engaging VERIFY.
5. The briefing lasts 20 seconds. The 180-second clock then starts. Hold the controls until ERIKA announces success or containment loss. After the debrief return the switches to OFF and trim to LOW. A held START cannot start the next round.

Unplugging the controller, stale or queued reports, or an unrecognized mapped position stop play. Reconnect, inspect the controls, recheck audio device numbers and deliberately relaunch. The game requires a fresh snapshot even after a crash. It cannot stop any independent Arduino lamp routine. Run under operator supervision until the hardware acceptance checks pass.
