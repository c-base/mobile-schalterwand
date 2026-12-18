# UNTER DRUCK · 01 Blackout

The Raspberry Pi runs the offline mission and ERIKA's voice. An Arduino Uno reports panel switches over USB serial. The game never sends a serial command. Lamp and meter control are disabled.

## Try the board simulator

Double-click **Board Simulator.cmd** on Windows or run `python app.py simulator` from the project directory with Python 3.10 or later. This opens a local browser panel. No Arduino, Raspberry Pi, package installation or internet connection is needed. The portable Windows executable also includes Python and the voice clips.

Turn the orange **START** knob on and follow the amber lamps. Click a selector to cycle it or click its printed setting. Use **4×** or **12×** to fast-forward, **Pause** to freeze time and **Reset** to clear the switches and start over. Sound is opt-in. The source version uses eSpeak NG for narration when installed, with a local browser voice as fallback. The green display always shows the current instruction.

Open **I/O monitor** to see all 12 switch reports, read recent transmissions, test a disconnect or switch to the three-control game. Moving an unassigned selector changes its report without changing the mission. Reconnecting reads the current positions and requires a fresh start. The simulator uses the same report parser, mapping validation and Blackout mission as the Pi. The provisional layout and virtual lamp and gauge behavior do not represent verified physical wiring. No USB device is opened.

The local server stops with Ctrl+C or after two minutes without a browser polling it. For automated tests run `python app.py simulator --no-browser --port 8765`. For the standalone Windows build install PyInstaller and eSpeak NG, then run `python -m simulator.build_windows`.

## Terminal and physical panel

Run `python app.py demo` to see a full scripted rescue without hardware or downloads. Run `python app.py mock` to play in a terminal. **S** starts, **R** powers reserve, **I** isolates, **2** sets trim to band and **V** verifies when requested. **Q** stops. Add `--device N` for sound after setup.

**Panel status** · Windows identified the Uno on COM5. It sent no bytes during two passive checks. Live play requires commissioning. No replacement firmware has been installed.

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
