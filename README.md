# UNTER DRUCK · 01 Blackout

The Raspberry Pi hosts the offline mission. The simulator runs the same mission on a computer without any hardware. The panel has 12 wired selectors and eight wired lamps. The four instrument windows are unwired. All 12 selector channels and eight lamp channels have been mapped on the physical Uno. The [replacement firmware and Pi console](docs/UNO.md) support individual lamp pulses. The game and Watch board keep USB receive-only.

## Try the board simulator

Double-click **Board Simulator.cmd** on Windows or run `python app.py simulator` from the project directory with Python 3.10 or later. This opens a local browser panel. No Arduino, Raspberry Pi, package installation or internet connection is needed. The portable Windows executable also includes Python and the voice clips.

Click **R01 START** and follow ERIKA's instructions and the highlighted control. Drag up or right to increase a setting, or click a selector to step through its positions. A focused knob also accepts the arrow keys, Home and End. Use **4×** or **12×** to fast-forward, **Pause** to freeze time and **Reset** to start over with neutral selectors.

The master volume knob outside the replica starts at 65%. Drag, scroll, or use arrow keys to adjust all program audio. Press **M** or click **Mute** to silence it. These two settings are saved per user across launches. Click either square grille to test its stereo channel. The browser needs a gesture to start audio. The source version uses eSpeak NG or a local English browser voice.

Open **I/O monitor** for the following tests.

| View | Controls |
|---|---|
| Signals | Inspect the live SW1–SW12 frame, event history and recent ERIKA transmissions. Disconnect and reconnect to test recovery. |
| Selectors | Right-click R01–R12 to change a role or choose continuous travel or 2–12 detents. The game reads the nearest supported contact. Role changes swap assignments and restart the mission. |
| Lamps | Click L01–L08 to select Auto, On, Off or Blink and set individual brightness. Return to Auto for mission guidance. |
| Instruments | M01–M04 display the reference markings by default. Choose a simulated quantity or a manual percentage to preview a working gauge. Select Unwired to restore the marking. |
| Stereo | Test SPK_L or SPK_R independently and watch both output levels. |

Bindings and output overrides stay local to the current session. Both editions start with virtual input and open no USB port. See [supervised input](docs/INSTALL.md#supervised-simulator-input) to play with a commissioned Uno.

### Watch physical switches

If the Uno is plugged into the Raspberry Pi, open **Watch Pi Board.cmd** on this PC and sign in to the Pi. If it is plugged directly into Windows, open **Board Simulator.cmd** or the portable executable. Choose **Watch board** and confirm only if the isolated panel can safely reset. Stop any other game using the serial port first.

Move one switch. Its channel flashes amber and the old and new readings appear under **Recent changes**. Use **Panel map** to match channel numbers to the 12 physical locations. **I/O monitor → Panel map** also works offline. Select **Rear** to compare the wiring and **Use panel order** to restore the measured channel assignments. Export edits as JSON for reuse. **Stop watching** releases the port and restarts the virtual mission. This inspection works without a game profile. It sends no USB commands. A silent Uno produces no readings. See [setup and troubleshooting](docs/INSTALL.md#watch-board).

The local server stops with Ctrl+C or after two minutes without a browser polling it. For automated tests run `python app.py simulator --no-browser --port 8765`. For the standalone Windows build install PyInstaller and eSpeak NG, then run `python -m simulator.build_windows`.

## Terminal and physical panel

Run `python app.py demo` to see a full scripted rescue without hardware or downloads. Run `python app.py mock` to play in a terminal. **S** starts, **R** powers reserve, **I** isolates, **2** sets trim to band and **V** verifies when requested. **Q** stops. Add `--device N` for sound after setup.

**Panel status** · On the fresh Raspberry Pi OS Trixie card, the operator heard stereo tones and ERIKA clearly through the 3.5 mm jack at 80% system volume in a quiet room. The Uno appeared on COM5 in Windows and `/dev/ttyACM0` on the Pi. Passive checks received no bytes. Live play still requires switch reports and commissioning. No replacement firmware has been installed.

- [Raspberry Pi installation and operator instructions](docs/INSTALL.md)
- [Hardware inventory, tests and remaining checks](docs/PANEL_MAP.md)
- [A4 crew guide and switch labels](docs/crew.html)

## Original design kit

A design and commissioning package for an original, screenless spaceship emergency engineering game on the c-base industrial panel. It is not a prebuilt game or a tested electronics configuration.

- AGENTS.md — complete design, story, procedures, architecture, sprints, and acceptance tests.
- scenarios/01_blackout.json — proposed data for the first fictional mission; conditions are descriptive, not executable.
- config/panel_profile.example.json — deliberately empty real hardware bindings and output approvals. Fill only after documented discovery and owner approval.
- audio/dialogue_en.csv — 50 original voice lines and trigger notes.
- audio/sfx_manifest.csv — sound effect search plan with fallbacks; no proprietary sound files shipped.

## Suggested first Codex prompt

> Read AGENTS.md and the supplied scenario/audio/profile templates. Build UNTER DRUCK for the actual panel connected to this computer. First identify the controller and existing intended protocol without modifying firmware or issuing speculative output commands. Commission the inputs and only known-safe approved outputs with me, create the mock backend and a playable Blackout mission, then connect it to the verified controls. Prioritize a screenless offline, self-resetting playable experience tonight. Use my sound-effects library and local TTS if available. Preserve existing source/firmware and avoid unnecessary dependencies. Ask me before firmware replacement, undocumented writes or any electrical work. Test success, failure, resets and disconnect behavior. Provide concise run/stop instructions and record which tests and capabilities were actually confirmed.
>
> Start with Sprint 0, then Sprint 1; proceed to polish and playtesting when the first mission works.

Extract this archive into a new project directory or copy AGENTS.md and the templates into the root of an existing owner-approved project. Do not copy passwords, private network credentials, personal photos or unrelated media into the repository.
