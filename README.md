# UNTER DRUCK · 01 Blackout

The Raspberry Pi runs the offline mission and ERIKA's voice. An Arduino Uno reports panel switches over USB serial. The game never sends a serial command. Lamp and meter control are disabled.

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
