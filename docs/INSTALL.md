# Blackout · Raspberry Pi operator guide

Run the Python game on the Raspberry Pi 4. Connect the Uno to the Pi over USB serial. The speakers use USB-A for power and a separate 3.5 mm cable for sound. Plug that cable into the Pi 4's stereo audio jack. The Pi needs no GPIO connection, cloud account, monitor or network during play. Setup uses a terminal and package downloads. No installer step flashes the Uno.

## First run

For a screenless Pi 4, use Raspberry Pi Imager to install Raspberry Pi OS Lite (64-bit) on a spare microSD. Imaging erases the selected card. Set a username, hostname, SSH access and network connection in Imager. The [headless setup guide](https://www.raspberrypi.com/documentation/computers/getting-started.html) covers first boot.

Extract the release ZIP into your home directory on Raspberry Pi OS. For the optional boot service, use the resulting path `/home/USERNAME/unter-druck`. From the extracted directory, as your normal operator user, run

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

## Watch board

Use one Arduino Uno R3 (USB 2341:0043) connected to the computer hosting the simulator. Opening the serial port may reset the Uno. Confirm isolation and stop any other game or serial monitor first. The portable Windows executable includes pySerial. From source, run the simulator with the project environment or install `pyserial==3.5`.

For an Uno attached to the Pi, use **Watch Pi Board.cmd** on the development PC. The shortcut uses the original card's saved host key and last known address if available. On a different machine or after an address change, run the following from the source directory with a verified SSH destination.

```sh
python -m simulator.pi alien@unter-druck.local
```

The launcher uses SSH with local port forwarding. It copies only the simulator and required resources into a temporary directory on the Pi and uses the installed game environment or system Python 3.10+ with pySerial. The game installation stays unchanged. Keep the terminal open and use one browser tab. Closing the tab stops input after three seconds and the temporary server exits after two minutes without polling.

The Pi launcher checks USB enumeration and opens the board confirmation in a new tab. Keep the SSH window open. On the local simulator, select **Watch board**. Confirm to listen at 115200 baud. Each valid SW1–SW12 line updates one selector. The initial reading establishes its position. Subsequent changes highlight for 1.4 seconds. **Open** means neither contact is closed. Both possible clock positions are displayed. An open contact can give the same reading. **Invalid** indicates conflicting contacts. Unseen channels and those silent for seven seconds show a dash.

The monitor keeps listening during silence as long as the browser polls. **USB open** means the serial port opened. If the byte count stays at zero while you turn a selector, the host has received nothing from the Uno. If bytes increase but records stay at zero, check the firmware's protocol and baud rate. **Offline** indicates a connection problem. Check the message, then retry after fixing the cause. The mission still requires complete, fresh reports.

**Watch board** is silent until you click a speaker grille. Use **Browser audio** to test the computer displaying the simulator. The Pi launcher also offers **Pi 3.5 mm jack** for a short left or right tone using the Pi's ALSA Headphones device. Turn the speakers down first. Both tests use the current master setting at the start of playback. A completed command does not establish that the sound reached the speakers. Neither test requires incoming switch reports.

The default placement uses the measured panel order. Open **Panel map** from Watch board or the offline I/O monitor. **Rear** mirrors each row while preserving front IDs. **Use panel order** applies the [verified layout](PANEL_MAP.md#rear-inspection-and-display-map). Move one physical selector at a time when the panel has been cleared for testing. Reassigning a channel swaps locations. Record the mechanical stop count separately. **Seen** lists distinct valid readings for this session. **Export map** saves selector assignments and stop counts. **Import map** reloads them into this tab without changing the mission profile. **Stop watching** returns to the virtual panel.

Watch board recognizes legacy loop counters and switch records. An optional receive-only extension accepts front-position reports such as `L01: On`, `L02: Off` or `L08: Blink` terminated by LF or CRLF. Each report expires after seven seconds. A question mark means no fresh report. [UD1](UNO.md) sends channel states in a single status line. The installed legacy sketch and the optional switch reader do not send lamp records. Reporting a commanded state would not prove the lamp physically lit. No channel number is inferred from a firmware LED name.

## Supervised simulator input

To play the mission with physical switches, use the source edition, install the normal project dependencies and commission the controls first. Only use this option on a secured, isolated low-voltage panel disconnected from machinery. Stop any running game or service using the serial port. Run this command on the PC connected directly to the Uno, with the confirmed profile present.

```sh
python app.py simulator --allow-panel --confirm-isolated
```

In **I/O monitor**, choose **Physical Uno** and confirm the serial connection. Opening USB can reset the controller. The simulator waits for two matching reports from the commissioned serial number. Report numbers identify logical channels. Their positions on the replica are provisional. The real panel provides inputs only. The lamps, instrument displays and stereo sound are still rendered on the computer running the browser.

Switch back to **Virtual Uno** to release USB and restart the virtual round. A missing profile, stale data or interrupted browser polling stops live input. Use **Retry** after checking the cause. The simulator uses the same Blackout mission in both modes. Keep one browser tab open.

## Check the audio

If the built-in jack is silent, a USB Audio Class adapter with a stereo 3.5 mm output provides an independent audio device. Connect the adapter to the Pi, leave the speakers' USB power connected, and move only the speakers' audio plug to the adapter. Run `python app.py devices` again and use the adapter's output number in the soundcheck below. The game accepts a named USB output without code changes. Confirm playback before saving the route.

Turn the speaker volume down and run `python app.py devices`. Look for the Pi's analogue output, often labeled **Headphones**. The speakers themselves won't appear as a USB audio device. Replace N below with the analogue output number shown on this boot. With owner consent, run the soundcheck and listen for “Kassandra. Engineering audio check.” Confirm that it comes from the panel speakers before starting the keyboard game.

```sh
python app.py soundcheck --device N --remember
python app.py mock --device N --gain 0.06
```

Type SAVE only after hearing the correct speaker. This records the device name, audio API and tested gain in `config/audio_output.json` on this Pi. If an output is missing, renamed or ambiguous, repeat the soundcheck. Choose a specific hardware output for unattended play. Keep this file local to the Pi.

Confirm intelligibility and volume in the room. The software ceiling is 0.20 of full scale. A software setting cannot establish room volume. Gain defaults to 0.06 for the check. Play with a saved output reuses that level. Explicit `--device N` without `--gain` uses 0.12. No system volume changes are made. In a terminal, M toggles mute, Q or Ctrl+C stops. No physical stop button is mapped.

## Commission the live switches

Only proceed with an owner-confirmed isolated low-voltage panel, secure on its casters, disconnected from any machinery. Opening an Uno serial port may restart its existing firmware. The host requests DTR and RTS off, and sends no application bytes.

1. Run `python app.py monitor --seconds 30`. A single matching Uno is selected automatically. If necessary add `--port /dev/ttyACM0` or `--port COM5` to select the correct enumerated port. The monitor prints changes and occasional SW1 reports. If there are no reports, see [the hardware notes](PANEL_MAP.md). A change-only protocol cannot supply the fresh snapshots required here.
2. Select latching controls. Use `python app.py commission --confirm-isolated` for five roles, or add `--reduced` for three. Leave all switches still until prompted. Start at OFF and LOW. Type a physical label/location for each role, move one control, hold it for two reports, then return it as prompted. The trim control needs three **distinct** raw positions. Left and right share one code. Choose two-position latches for binary roles.
3. Review the observed map, type SAVE and fill in the [removable labels](crew.html). The private `config/panel_profile.json` stores the Uno serial number, physical locations and ordered positions. If commissioning on the laptop, copy that file separately to the Pi. It is intentionally excluded from Git and the generic release. Preserve the old file before remapping.
4. Run `python app.py check` to match both saved device identities without opening the serial port or playing audio. Then run `python app.py play`. Wait for two matching reports and ERIKA's ready message. Only labeled switches matter. Follow START, RESERVE BUS, DRIVE ISOLATE, THERMAL TRIM and VERIFY. In reduced mode trim and verification are automatic. Use START alone at the beginning. Keep other switches still when engaging VERIFY.
5. The briefing lasts 20 seconds. The 180-second clock then starts. Hold the controls until ERIKA announces success or containment loss. After the debrief return the switches to OFF and trim to LOW. A held START cannot start the next round.

Unplugging the controller, stale or queued reports, or an unrecognized mapped position stop play. Reconnect, inspect the controls, recheck audio device numbers and deliberately relaunch. The game requires a fresh snapshot even after a crash. It cannot stop any independent Arduino lamp routine. Run under operator supervision until the hardware acceptance checks pass.

## Optional startup on power-up

After confirming a physical round, stop the foreground game with Q. From the project directory on the Pi, use the same operator account that saved the profiles. The following commands install and enable a systemd service. Keep the system running under the operator's regular username.

```sh
sudo install -m 0644 deploy/unter-druck@.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now "unter-druck@$USER.service"
sudo systemctl status "unter-druck@$USER.service"
```

The service waits up to 15 checks for the Uno and audio device to appear. Players must still switch START on. If the panel disconnects later, the service stays stopped until the operator restarts it. To inspect, stop, deliberately restart or disable startup, use the corresponding command below.

```sh
sudo journalctl -u "unter-druck@$USER.service" -n 40
sudo systemctl stop "unter-druck@$USER.service"
sudo systemctl restart "unter-druck@$USER.service"
sudo systemctl disable --now "unter-druck@$USER.service"
```
