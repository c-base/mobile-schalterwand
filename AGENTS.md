# UNTER DRUCK — Codex build brief
## Screenless emergency engineering simulator for c-base
**Design version:** 0.1 · **Date:** 2026-12-18 · **Status:** production brief, not tested on the physical panel

### /goal
Build an original, fully offline, screenless spaceship emergency engineering game for the repurposed industrial control panel at c-base. The panel is roughly 1 m wide and 1.7–2 m high, mounted on casters, with approximately 30–40 controls, square annunciator lamps, possibly analog meters, and stereo speakers. Its controller may be an ESP32, Raspberry Pi Zero, or something else. These are owner-provided estimates, not verified specifications.

Deliver a genuinely playable first mission tonight. Preserve the existing firmware and hardware wherever possible. Use the actual observed panel capabilities to determine the final binding, not the sample bindings in this kit. Do not require a monitor, touchscreen, cloud service, or network connection for gameplay. A laptop terminal is permitted for development, diagnostics and operator setup only.

**The first playable round matters more than a beautifully engineered framework.** Get three distinct inputs and one controlled output working safely, then a recognizable crisis loop, then polish and expansion. Do not start by porting the game to an engine, installing a stack of services, building a dashboard, or replacing working panel firmware.

## 1. What this experience is
**Title:** UNTER DRUCK (Under Pressure)
**Ship:** KSS Kassandra, an obsolete deep-space freighter.
**Year:** 2187.
**Players:** 1–3, designed for two cooperating people; three only if the physical layout comfortably accommodates them.
**Target duration:** 3–5 min for a walk-up novice including orientation and ending; skilled players may finish sooner.
**Tone:** 1970s/1980s industrial science fiction, East German machine-room typography, audible machinery, and a dry emergency computer. The technology looks and sounds older than its operators, because it is.
**Goal:** Keep the ship alive using the last working emergency engineering console.
**No screen, no phone, no QR requirement, no obligatory manual, no background score needed.** The panel is the game. Use printed removable labels and an optional printed quick reference.

Core design promise:
- The player can tell what is wrong from the lamps, meter and computer.
- An action produces an immediate, comprehensible response.
- Actions genuinely affect a fictional interconnected system; it is not merely a random order of button presses.
- Players never need a hidden switch, an arbitrary code or a real engineering skill.
- Failure can be theatrical, but the equipment itself is never put at risk.
- A complete round can be started and reset without an operator or laptop, once installed.

## 2. Story and setting
The Kassandra is transporting replacement components for an outer-system mining station when an uncharted cloud of charged debris disrupts its experimental phase drive. Its primary computer loses contact with the ship's control network. The flight deck is dark. The last surviving control network is an old hardwired emergency console, originally fitted to the ship during a refit in 2143.

The console is controlled by ERIKA: Emergency Regulation and Integrated Kassandra Assistance. ERIKA is not a conversational chatbot. It is an archaic but highly reliable industrial controller with a limited voice interface, impeccable procedural knowledge, and the empathy of an office printer.

The crew has to transfer to the reserve electrical bus, disconnect the unstable phase-drive subsystem, regulate the fictional thermal buffer, and confirm stable emergency operation before the containment system gives way.

ERIKA is deliberately calm at first, increasingly terse under pressure, occasionally deadpan. It is never actively hostile, and it always gives correct instructions in the beginner mission. No existing fictional character, franchise, movie dialogue, soundtrack or game assets are reproduced. Use original lines and sounds or licensed/owner-supplied assets.

### Opening
Quiet transformer hum. Intermittent relay clicks. A slow white standby lamp.

> ERIKA: “Emergency regulation system online. Primary computer not responding.”
> “This is the Kassandra. Emergency engineering personnel required.”
> “If you can hear this message, press START.”

On start:
> “Attention, engineering. The ship has suffered a phase-drive fault. This console is now in manual control.”
> “I will identify the affected systems. Follow the indicated controls. Flashing lamps require attention. Steady lamps confirm operation.”

A short hull impact shakes the *soundscape* only. The first lamp changes from calm to warning.

> “Main distribution bus unstable. Reserve bus available. Engineering, transfer to reserve power.”

### Ending
Full success: a final relay clunk, alarms fade, a steady quiet hum, stable needle; a delayed radio voice says “Kassandra, we have your beacon. Hold position.” ERIKA: “Emergency operation verified. All crew accounted for. You may now resume panicking at your discretion.”

Failure: fictional containment failure indicated by a brief low, non-startling impact effect; lamps decay to a known safe idle pattern; silence. ERIKA: “Emergency simulation terminated. Containment lost. The next crew will be along shortly.” Say explicitly that it's a game, especially in public. No physical effects, fog, smoke, compressed air, startling volume, power cuts, or room-wide strobe.

## 3. Design inspiration (not replication)
- **Space Alert (Czech Games Edition):** an audio soundtrack communicates threats and keeps real time; take the principle of voice-led urgency and overlapping tasks. https://www.czechgames.com/games/space-alert
- **Spaceteam:** players communicate time-sensitive technical tasks around distributed controls; take the social energy, but replace random jargon and screen panels with legible physical systems. https://play.google.com/store/apps/details?id=com.sleepingbeastgames.spaceteam
- **Keep Talking and Nobody Explodes:** different people cooperate through partial information; optional later printed procedures for a second player. https://keeptalkinggame.com/
- **Apollo 13 (history):** a compelling engineering emergency comes from limited resources, imperfect information and trade-offs, not a villain. Inspired by constraint-driven improvisation, not real aerospace operating procedures. https://www.nasa.gov/missions/apollo/the-hard-won-triumph-of-the-apollo-13-mission-45-years-later/
- **Apollo's DSKY:** distinctive status/caution annunciators make discrete states intelligible. https://www.nasa.gov/wp-content/uploads/static/history/alsj/LM08_Guidance-Navigation-Control_ppGN1-48.pdf
- **1970s industrial sci-fi cinema:** functional, worn machinery, sparse announcements, quiet tension, imperfect radio. Use an original mood and original fiction rather than replicating an existing spacecraft, interface, score or dialogue.

## 4. Rules of engagement for hardware
Treat the panel as unknown hardware until proven otherwise. The existing firmware may already expose a perfectly usable protocol. Do not guess its pin mapping, voltages, output driver topology, serial commands, GPIO direction, or speaker interface. Do not assume any old switch is safe to power directly. The old panel's provenance is not confirmed.

Before any automated output operation, have the panel owner confirm that the relevant circuits, power supply and drivers are suitable and isolated for low-voltage interactive use. No connection to real machinery, mains, building control systems, energized relay contacts or unverified vintage circuits. Do not open or modify powered electronics. Do not defeat any fused protections, grounding, interlocks or other safety provisions. If documentation or owner confirmation is missing, continue in mock mode and ask. Physically secure the tall panel and lock its casters if supported. Keep exits free.

### 4.1 Inventory and preserve (sprint 0)
1. Owner identifies how the panel normally powers on and demonstrates known safe working controls.
2. Photograph front, labels, groups and the existing connections with permission. Record obvious components and controller identity from existing labels/docs. Do not infer circuit voltage from appearance.
3. Identify existing interfaces from safe OS enumeration: USB device descriptors/serial ports, device class, known local network endpoints if owner supplies them, existing project/repository and service logs. No broad network scanning, speculative writes or invasive probing.
4. Save an inventory and backup of accessible existing source/config/firmware, consistent with the owner's workflow. Do not unlock a protected controller or flash/read raw firmware unless explicitly approved and using its proper documented process.
5. Connect through the existing intended interface. Start passively; capture only known telemetry or read-only input events. If it is a HID, inspect the input events; if serial/network, understand the documented message format first.
6. In an interactive commissioning session, an operator moves one physical control at a time through all allowed positions. Associate observed stable events with physical IDs and labels. Test momentary and latching behaviors including release, rotary direction, analog range, and initial snapshots.
7. With the owner, confirm each known-safe *output* individually using its documented control mechanism and a short low-rate test. Never all-on test unknown outputs. Check actual lamps, sound path, and whether meter outputs are controllable. Any uncertainty -> unmapped, disabled.
8. Save panel_profile.json (or equivalent), photos separately, and a human-readable mapping list. A newly discovered control is NOT automatically authorized for output.

### 4.2 Input and output characteristics
Record for every discovered control:
- stable physical ID (e.g. IN_07) and location coordinates/row/column/label;
- type: momentary, toggle, multi-position, incremental rotary, analog absolute, encoder, unknown;
- protocol address/path, polarity and raw observed values, initial state, debounce;
- calibrated range, detents, deadband, repeat rate;
- mapped logical role, or explicitly unused.

For each lamp/meter/audio channel:
- stable output ID, type, color/physical label, driver/API capabilities;
- permitted command range/known safe output levels;
- safe idle state, whether independently addressable, update limits;
- verified owner-approved status and last tested date.

Existing firmware may expose input events but no lamp operations. If so, preserve it and do not invent commands. First viable game can use audio plus a verified lamp or physical illuminated button, followed by extra output support later with permission. No physical meter drive unless its control and calibration are documented. A decorative or input-only meter stays decorative.

### 4.3 Offline architectures
Prefer a host process in Python 3 (or the existing codebase's language) on the connected laptop. Use the existing device protocol if usable. No Godot dependency required; no rendering. If it turns out to be a Raspberry Pi with a suitable software runtime, deployment can later run locally as a service. If it's an ESP32, initially leave the simulation/audio on laptop and adapt the existing firmware's intended protocol.

Options (only choose after discovery):
- USB HID input, documented output reports: separate HID adapter.
- USB serial: parse existing framed protocol; do not send speculative commands. Use reliable read/write queues.
- Existing network API/MQTT/local TCP: use documented endpoints on isolated local network.
- Existing local service/library/repository: integrate it first.

All discovery, bindings, hardware drivers, and diagnostics are separate from the simulation. A fake adapter must run the full game without hardware.

## 5. Control vocabulary and panel binding
Do not assign roles based on guessed physical coordinates. Preserve existing labels if helpful; use removable printed labels if ambiguous. Do not permanently alter vintage hardware tonight.

| Logical role | Preferred physical control | Fallback | Priority |
|---|---|---|---|
| START / NEW CREW | Large momentary button | dedicated safe long-press action on mapped button | MUST |
| ACK / REPEAT | Momentary (optional separate) | START button in active game, short press | SHOULD |
| RESERVE BUS | Latching toggle | momentary toggles logical value; lamp shows state | MUST |
| DRIVE ISOLATE | Latching switch | momentary toggles logical value | MUST standard |
| THERMAL TRIM | Analog dial or detented selector | two buttons step +/-; if single button use labeled discrete cycle | MUST standard |
| VERIFY / SAFE MODE | Distinct momentary button | START while in final verification phase (announce it) | SHOULD |
| LOAD SHED | Latching toggle | momentary toggle | OPTIONAL |
| DIAGNOSTIC | Rotary selector or button | ACK cycles/speaks systems | OPTIONAL |
| RADIO BEACON | Button | automatic on win | OPTIONAL |
| AUX COOLING, BUS B, SENSOR RESET etc. | extra controls | add in later scenarios | LATER |

Aim for six active roles in the standard first mission. If fewer controls are usable, enable reduced mode: combine START/ACK/VERIFY by explicit phase, use one switch for reserve and one for isolation, and replace trim with a single discrete trim toggle. Never silently change what a physical control does mid-mission except the explicitly announced multifunction START button. A three-input demo can combine reserve/isolation in two toggles and treat thermal stabilization as automatic after isolation. Use the complete game on a richer binding when possible.

Momentary toggles are logical state, not hardware state. Latching controls reflect the actual position; on start, use a known snapshot and require safe neutral positions if needed. If a desired position is already present, say it is satisfied or clearly ask the crew to move it back before the next start. Do NOT require an invisible edge for a latching switch. Unknown or stale inputs never count as a successful action.

### Output language (color-independent)
- White/available lamp slow pulse (about 0.5 Hz) = waiting/start/available; active prompt uses a visibly distinct pulse.
- Fault lamp solid or slowly pulsing = persistent warning; the style is accompanied by a voice cue.
- Steady corresponding status lamp = subsystem confirmed.
- Off = not active/unknown, as documented; do not use off alone to communicate critical data.
- Color helps, but red/white are enough. Every essential condition is also communicated verbally.
- Do not use any rapid flashing, all-panel strobe, or high-volume sirens. Start conservative, use localized steady lights and brief gentle slow pulses. Avoid sounds that can be confused with real building alarms. An owner/operator can mute/abort independently.
- If the discovered lamps lack local pairing, designate one or more zones and refer to physical labels/position. If RGB is available, use it sparingly; color must never be the sole information channel.
- If two useful analog meters exist, designate fictional POWER and CORE STRAIN. If one exists, prefer CORE STRAIN; voice speaks POWER. If zero, use lamps and speech. Do not push an unverified analog gauge to full scale.

For all mapped control actions, acknowledge within ~100 ms with a soft local click/tone or status change, including wrong-phase actions. Wrong/unsupported action gets one calm explanation and is rate-limited; unmapped controls are logged but do not get fake effects or trigger actual unknown outputs.

## 6. Core gameplay: Mission 01 — Blackout
**User-visible briefing:** restore reserve bus; isolate phase drive; regulate thermal buffer; verify emergency operation.

Round starts on explicit START, not a random interaction while attract mode is playing.

### Recommended state machine (first playable)
IDLE -> ORIENTATION -> CRISIS -> TRANSFER -> ISOLATE -> REGULATE -> VERIFY -> WIN / FAIL -> RESET -> IDLE.

ORIENTATION ends after the short tutorial (~15–25 seconds) and gives no penalty. Start a monotonic 180-second normal countdown on entry to CRISIS. TRANSFER, ISOLATE, REGULATE, VERIFY are guidance milestones, not artificial locks on harmless early actions. Start on three verified inputs/audio if necessary. Make first correct action possible within five seconds of the first command.

| Stage | What players perceive | What they do | Successful feedback |
|---|---|---|---|
| 1 Reserve | Impact; main fault lamp; system voice | Enable RESERVE BUS | Healthy electrical hum; reserve status steady; electrical power rises |
| 2 Isolation | Drive strain rising; drive warning | Set DRIVE ISOLATE to isolated | Distant drive spins down; warning softens |
| 3 Regulation | Thermal buffer above target; needle moves | Trim within the indicated target band; use meter/voice and steady/pulse feedback | Strain falls visibly/audibly, normal hum returns |
| 4 Verification | Stable status and confirmation lamp | Press VERIFY when asked, maintain healthy conditions | Five-second stability check, then radio rescue and success |

Key hook: the crew cannot simply turn everything on. Isolating the phase drive without reserve power results in a low power bus; excessive cooling increases strain on reserve power. The simulation responds causally and offers recovery guidance. Isolating is reversible, reserve is reversible, trim is adjustable; feedback explains bad choices.

### Fictional numerical simulation (initial tuning, not actual engineering)
All values are unitless gameplay quantities 0..100. Do not use as a model of real reactors or spacecraft. Update with fixed simulated dt (e.g. 0.1 s) and use monotonic wall time for deadline; do not run the sim faster on a fast laptop. Keep math entirely testable without hardware.

Initial: reserve OFF, isolate OFF, trim 20%, bus power P=45, core strain H=62, reserve capacity R=100, deadline 180 s. Starting physical positions may require a reset; apply the physical profile's verified initialization rather than falsifying hardware state.

At each tick:
- P_target = 78 if reserve ON and R>0; otherwise 18 when drive isolated, 45 when drive connected. Approach target by P += clamp(P_target - P, -12*dt, 12*dt).
- If drive NOT isolated: H rise 0.22/s when power healthy; +0.10/s when P<60. If trim in band, reduce rise by 0.08/s (cannot fully fix a connected drive).
- If drive isolated: when P>=60 and trim in [45,75], H falls 0.85/s; when power adequate but trim outside band, H rises 0.04/s; when P<60, H rises 0.20/s.
- For trim >75 while reserve is on, add 0.15 strain/s (wasteful thermal mode).
- Reserve drains only while supplying power: base 0.12/s, +0.14/s for trim >75, +0.08/s while drive still connected. Clamp R>=0.
- H and P clamp to 0..100. A fail condition is H>=100 or deadline reached. If at exactly the same tick, failure wins over verification (deterministic).

Milestones:
1. Reserve enabled and P>=65 for 2 continuous seconds.
2. Drive isolated with reserve ON and P>=60 for 2 seconds.
3. Thermal trim in band, H<=35, reserve ON, isolate ON and P>=65 for 3 seconds.
4. VERIFY is accepted only at milestone 3 with current conditions healthy, R>=15. Keep conditions healthy continuously for 5 seconds after VERIFY; if interrupted, explain and return to regulation. Win if dwell completes before deadline.
If milestones regress, guide the earliest unresolved condition. Milestone announcements are rate-limited and do not repeat with every tick. Use illuminated sector labels rather than an unexplained abstract number.

These sample constants give a quick crew roughly 35–55 seconds of stabilization plus briefing, while a novice can take 2–3 minutes. Tune after seeing the panel. Do not artificially delay a win to force a target session length. The 180-second beginner clock can be extended in accessibility mode. H evolves after the initial impact; if the crew does nothing, it reaches the fail threshold before deadline. The three-input reduced mode sets trim automatically to 60 on successful isolation and auto-verifies after 5 seconds of good state.

### Helpful director
Speak the most important unresolved action when entering a stage. Retry hints after roughly 10 seconds, no more than one every 8–12 seconds. Do not make players wait for the computer before acting. Pressing ACK silences nonessential repeats/acknowledges but never repairs anything; pressing again can repeat current instruction. If using the shared START/ACK/VERIFY button, phase semantics must be announced and physically labeled.

Example wrong actions:
- Isolation without reserve: “Reserve bus unavailable. Restore reserve power to support thermal regulation.”
- Trim too high: “Thermal trim above the recommended range. Reduce trim slightly.”
- Trim too low: “Thermal trim below target. Increase trim.”
- Early verify: “Verification unavailable. The indicated system is not stable.”
- Returning reserve OFF: “Reserve bus disconnected. Restore supply.”
- Good changes: “Reserve power established.” / “Phase drive isolated.” / soft confirmation chirp.

For analog trim, provide low/inside/high feedback immediately and announce entry/exit only, not a spoken number on every sample. When within band but H remains high, “Thermal regulation active. Hold current setting.” On progress: “Strain decreasing.” If stress is dire: “Core strain critical. Correct the indicated fault immediately.”

Avoid audio pile-up: a single speech queue with priorities (critical > current-stage instruction > confirmation > optional flavor); replace obsolete pending hints immediately and duck ambient audio during speech. Critical warnings should not eclipse the actual recovery instruction.

### Difficulty tiers
Training: no fail clock or generous 240 s, explicit labels and repeated hints, succeeds via assistance.
Standard: fixed mission above; all required inputs reachable; optional random start trim only if bound and announced.
Expert: 150 s; two correlated faults; fewer hints; optional LOAD SHED tradeoff with separate reserve drain; random seed recorded.
Never randomize physical control meanings during a game. Validate generated scenarios for solvability on a panel capability profile.

## 7. Audio and lamps — the cinematic engine
Use the supplied script in audio/dialogue_en.csv as a content starter. It is not prerecorded audio. Index the user's existing sound effects library without moving or modifying originals. Prefer licensed/owner-supplied WAV/OGG clips, or generate simple original sounds. Don't source existing movie alarms/music/voice lines. Pre-render speech offline where possible (user already has access to offline TTS options like eSpeak NG, SAM, Kokoro; confirm what is actually installed). Sound like an original old industrial speech synthesizer; clear consonants matter more than an elaborate effect. Add subtle bandpass/radio/relay texture only if intelligibility survives. Optional German voice pack later; do not mix languages mid-round.

Layers:
- room/engine ambience: quiet looping fan and transformer hum, fade in/out, no hard loop seams;
- electrical bus: low hum with pitch/volume indicating P;
- strain: pulsing mechanical resonance driven by H, ramping slowly;
- control action: soft relay click, response tick, confirm tone;
- stage transition: impact, electrical drop, motor spin-up, drive spin-down, thermal hiss;
- warnings: restrained distinctive two-note advisory (not a real emergency siren), escalating with state, limited repetition;
- speech: ERIKA center or mono-compatible; always intelligible over everything;
- spatial flavor: left-side drive grumble, right-side auxiliary machinery when appropriate. Never make stereo location the sole clue;
- end: quiet rescue radio, stable hum and confirmation; failure short impact and decay, then low safe standby.

Owner sets a conservative master level before public play, with a limiter and hard software ceiling; use smooth fades and tests at low volume. No clipping, surprise blasts, room-shaking bass, actual alarm imitations or simulated power interruption to building systems. Provide a locally accessible mute/stop. If panel speakers cannot be driven via supported interface, initially use the laptop's audio output / existing confirmed speaker connection with owner consent.

Asset lookup manifest concept: ID, relative path, source/license, duration, peak/RMS, loop yes/no, category, priority, fallback. Required audio IDs: standby_hum, relay_click, confirm, reject, impact_soft, bus_drop, aux_spinup, drive_spindown, strain_loop, thermal_loop, caution, limit_warning, verified, fail_decay, rescue_radio. Missing clip -> safe synthesized cue or silence with speech. Missing speech -> local TTS if available, or pre-record core script; a no-speech game is NOT equivalent unless a printed guide and explicit accessible lamp feedback can fully explain it.

## 8. Attract and walk-up design (important for c-base)
At idle: one dim/steady lamp or slow localized pulse and quiet identifiable ambient hum. Avoid constant loud announcements. Every ~60 seconds (optional and owner-controlled), short line “Emergency engineering console ready. Press START.” The user can stand at it without feeling compelled to press every switch.
At start: give players ten seconds to gather; one announces tasks while others operate the relevant areas. Audio and labels suffice even if a friend arrives late. Printed instruction plaque:
  UNTER DRUCK / EMERGENCY ENGINEERING SIMULATOR
  1–3 crew · approx. 3 minutes
  Press START. Listen to ERIKA. Correct the indicated faults.
  Flashing = attention. Steady = confirmed. Play only the labeled controls.
  HOLD STOP or use operator stop to end a session (only if verified & actually mapped).
  This is a game, not building equipment.
No false promise that a physical stop exists; print only after mapping it or list the actual operator mechanism. Avoid lamps distracting the entire hall.

Roles: chief engineer works power/isolation; thermal officer turns trim and watches meter; flight officer listens, repeats directions and verifies. Roles are suggestions, not hard player assignments. A solo player can do every required action sequentially, with a usable reach/clearance. Avoid requiring simultaneous distant actions tonight. Co-op synchronized actions can be a later optional mode only after physical reach is verified.

Reset: automatic debrief then reset instructions. Latching controls must return to the expected positions or be explicitly accepted into a new safe start snapshot. Speak/list labels of specific mismatches, without cycling endless warnings. Show ready lamp only after complete reset. If a faulty switch prevents reset, operator can enter diagnostics/abort, not bypass live state.
No punishment in idle; no state leaks, delayed speech or lamp commands from previous session. Attract never acts as live gameplay.

## 9. Implementation architecture
Use a simple architecture with asynchronous I/O boundary, deterministic simulation and no GUI requirement. Avoid abstraction theater.

Suggested tree (adapt to existing repo):
- app.py / main.py — entry point, configuration, commands
- core/model.py — pure fictional state/tick
- core/director.py — mission state, milestones, hints, final outcome, reset
- hardware/base.py — abstract typed input/output and snapshot capability
- hardware/mock.py — deterministic virtual panel, terminal or scripted event input
- hardware/<actual_device>.py — only documented, verified protocol
- hardware/mapper.py — profile normalization, calibration/debounce, logical actions
- audio/player.py — local clip playback, queue, ducking, limiter/mute
- config/panel_profile.json — commissioned real profile (sample supplied is UNBOUND)
- scenarios/01_blackout.json — data & text references; sample not yet runnable
- audio/dialogue_en.csv — original localized script IDs
- tests/ — deterministic unit/integration tests, canned event traces
- docs/INSTALL.md, OPERATOR.md, PANEL_MAP.md, CHANGELOG.md

Interface contract (example; adapt to verified protocol):
  input event {id, kind, value, monotonic_ms, sequence, source}
  snapshot {generation, monotonic_ms, values}
  output intention {logical_id, mode, value, priority, expires_ms}
  logical action {role, value, edge, monotonic_ms}
  hardware backend get_snapshot(), poll_events(), set_verified_output(), close()
Modes off, steady, slow_pulse, meter normalized only where supported. Translate to documented hardware commands solely in adapter. Output scheduler accepts updates on change, coalesces, rate-limits and deduplicates. No output to unapproved IDs. Actual wire formats are intentionally unspecified; do NOT treat these as serial messages.

The state machine consumes normalized events, not pin numbers. Log internal game state separately from real device readings. On connection loss: pause/abort round, silence audio, request known safe idle on reconnect if possible; do not assume there is control while disconnected. Require fresh snapshot and operator-approved restart. Use a generation ID so queued events from a previous connection/session cannot trigger actions. Use a heartbeat/watchdog only if supported by owner-approved existing firmware or after an explicit firmware-change decision.

Keep game offline. Do not require LLM inference during play. Use prerecorded lines for the exact scripted game. Version number in operator startup log and end-of-game console (no display on panel); match repository tags/releases later. Avoid collecting personal data, recording players, or requiring cloud authentication.

## 10. Tonight's sprint sequence (stop at the first viable build if time runs out)
Time estimates are illustrative for a cooperative panel; discovery may take much longer.

### Sprint 0 — Commission & mock (15–45 min, or longer)
- Owner review, controller discovery, inventory, backup.
- Determine minimum verified control/feedback set, choose profile mode.
- Create fake adapter and single terminal command to demonstrate normal play to a stop.
- If no hardware protocol available, ship the mock demo and record blocker; do not reflash blindly.

### Sprint 1 — First loop (30–45 min)
- Bind START, reserve, isolate, trim or reduced mode, optional verify.
- Waveform/speech placeholders: impact, command, confirmation, win/fail.
- Implement 1-state-model + mission director with timers, raw events, safe lamp scheduler and reset.
- Run same tests with mock and actual known-safe channels. Confirm input event latency, action feedback and no stuck lights; verify that physical latching state is respected.
- Check normal success, timeout/failure, invalid action, early verify, switch reset and disconnect.

### Sprint 2 — Atmosphere (30–60 min)
- Find and map audio in owned library, prerender original speech.
- Implement ambient layers, priorities, slow pulse, meter mapping if confirmed.
- Print temporary panel labels/quick-start; place controls for 2P walk-up.
- Test at intended room volume under owner supervision, including muting/stopping.

### Sprint 3 — Real people (15–30 min)
- Ask 3–5 unfamiliar consenting players to play without instruction except the panel.
- Observe time to first useful action, requests for help, problems finding labels, difficulty of meter, missed directions, reset time. No video or voice recording required.
- Change only the largest friction points. Retest first-timer success. Tag v0.1.0.
- Keep a list of unused controls and future missions; do NOT cram 40 controls into mission 1.

### Sprint 4 — Later
Scenario pack, operator training mode, more roles, translation/localization, local deployment, reusable panel profile wizard, reliability improvements, optional printed manual and maintenance puzzles.

## 11. Acceptance criteria
- Full mock simulation offline succeeds, fails, resets deterministically with test inputs.
- A verified actual-panel session starts, identifies at least one system problem, changes the fictional state through physical controls, gives audible/status feedback, and concludes with a clear result.
- With all standard roles supported, mission implements all four milestones and no hidden keyboard/mouse actions are needed.
- Three consecutive start/play/reset cycles; one success and one intentional fail; no leftover old timers, speech or stale commands. Test disconnect during crisis, reconnect, fresh snapshot and deliberate restart.
- Rapid control manipulation and switch bounce do not crash the game, stage-skip via duplicates, saturate audio or spam outputs.
- Holding a switch from last game cannot trigger next game's START. Physical snapshot/neutral reset handled explicitly.
- Every assigned action has immediate feedback; every essential fault has a voice/textual physical label or non-color cue. Wrong actions are reversible and receive instructions. Idle control activity does not start a crisis.
- Attract, orientation, crisis, win/fail, reset do not require player screen or external network.
- No undocumented writes, unapproved outputs, guessed pin numbers, firmware flashes, or electrical changes.
- Operator can stop/mute; output remains within verified driver constraints. No unsafe room-wide effects. Record any test not actually performed and any unsupported roles rather than claiming success.
- Commit code, data files, run instructions, test outputs, version, inventory, remaining blockers. Keep owner-provided assets in place and use relative configured paths; never publish them without permission.

## 12. Future scenarios (do not build tonight unless the first is solid)
1. **Blackout** — reserve/drive/thermal; introductory ship engineering.
2. **Dead Reckoning** — fictional navigation oscillation; align two meter readings using separate dials, maintain a narrow stable band while another player corrects a power fault. Simulated only.
3. **Silent Running** — minimize fictional acoustic emissions without overloading thermal buffer; sudden protocol demands more power. Audio slowly disappears as success approaches.
4. **The Long Night** — battery conservation; selectively shed nonessential subsystems while preserving crew-support indices. Trade-offs and survival scoring.
5. **Someone Is Home** — a radio contact gives contradictory readings; one failed indicator is identified by an explicit diagnostic test and backup data. No jumpscare dependency. Fair hints; never lie without a way to diagnose it.
6. **Crossed Wires** — two failed subsystems interact; printed maintenance card for second player. Physical controls retain meanings; problems vary by seed.
7. **Rescue Window** — restore a beacon frequency by matching a needle/tone, keep stable output and listen for a distant response.
8. **Night Shift** — deliberately relaxing, ASMR-like endless maintenance mode: intermittent tasks, warm machinery hum; an attract/demo variant for quiet venues.

Expert scoring options: crew survived, time remaining, reserve capacity, lowest/highest strain, recovered faults, help requested. Speak only a short debrief (“Reserve capacity: 72%. Emergency operation restored.”). Save anonymous local summary logs for balancing. Do not introduce a scoreboard screen.

## 13. Handoff procedure
Place this file and companion templates in a fresh project or existing owner-approved repo. Execute Codex with the panel attached through its normal safe interface. Ask Codex to read AGENTS.md and the templates, inspect the actual hardware passively, and build Sprint 0–3. Let Codex stop and ask for an owner decision if undocumented outputs, firmware changes, or electrical work would be required. Do not attempt to automate physical probes by guesswork.

Supplied templates are illustrative, unbound, not executable, and not hardware validated. The target is a working *game* once the real interface has been discovered, not arbitrary remote control of the panel.
