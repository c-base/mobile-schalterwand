"""UNTER DRUCK host. All serial access is receive-only."""
import argparse
from contextlib import contextmanager, closing
import os
import sys
import time
import wave

from audio import player, route
from core.mission import Mission, NEUTRAL
from hardware.panel import PROFILE, ROLES, Profile, Stream, commission
from hardware.uno import find_uno, monitor, open_port

VERSION = "0.2.0"


@contextmanager
def keyboard():
    """Nonblocking single keys for the operator. Also runs without a TTY."""
    if not sys.stdin.isatty():
        yield lambda: ""
    elif os.name == "nt":
        import msvcrt
        yield lambda: msvcrt.getwch().lower() if msvcrt.kbhit() else ""
    else:
        import select
        import termios
        import tty
        previous = termios.tcgetattr(sys.stdin)
        try:
            tty.setcbreak(sys.stdin.fileno())
            yield lambda: os.read(sys.stdin.fileno(), 1).decode("ascii", "ignore").lower() \
                if select.select([sys.stdin], [], [], 0)[0] else ""
        finally:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, previous)


def show(game, audio, lines, mixer=None):
    for event in game.drain():
        if event in lines:
            print(f"{game.phase:12} {lines[event]}", flush=True)
        if audio:
            audio.emit(event)
        if mixer:
            mixer.events.append(event)
    if audio:
        if not audio.healthy():
            raise ConnectionError("Audio stopped. Check the speaker and restart.")
        audio.update(game.power, game.strain, game.isolated, game.trim)


def demo(reduced, fail, wav=None):
    """Accelerated, no devices or sleeping. Optionally render to an offline WAV."""
    game = Mission(reduced)
    mixer = None
    if wav:
        rate = 22050
        wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        mixer = player.build_mixer(rate, reduced, gain=.20)
    script = {11: ("start", True)}
    if not fail:
        script.update({38: ("reserve_bus", True), 48: ("drive_isolate", True)})
        if not reduced:
            script[56] = ("thermal_trim", 60)
    lines = player.lines(reduced)
    result = None
    verify_at = reset_at = finish_at = None
    for second in range(250):
        if second in script:
            game.action(*script[second])
        if game.phase == "VERIFY" and verify_at is None:
            verify_at = second + 8
        if second == verify_at:
            game.action("verify", True)
        if game.phase in ("WIN", "FAIL") and result is None:
            result = game.phase
            print(f"T+{second}s | {result} | strain {game.strain:.1f}, capacity {game.capacity:.1f}")
        if game.phase == "RESET" and reset_at is None:
            reset_at = second + 12
        if second == reset_at:
            game.snapshot(NEUTRAL)
            finish_at = second + 5
        show(game, None, lines, mixer)
        if wav:
            mixer.update(game.power, game.strain, game.isolated, game.trim)
            for _ in range(50):
                wav.writeframesraw((mixer.mix(rate // 50) * 32767).astype("<i2").tobytes())
        if second == finish_at and game.phase == "IDLE":
            if result != ("FAIL" if fail else "WIN"):
                raise RuntimeError("Unexpected demo outcome")
            return
        game.advance(1)
    raise RuntimeError("Demo did not reset")


def run(reduced, audio, stream=None, profile=None):
    lines = player.lines(reduced)
    if stream:
        print("Waiting for two matching reports. Hold switches still.", flush=True)
        positions = profile.map(stream.stable())
        print(f"Report period ~{stream.period:.3f}s | {positions}", flush=True)
    else:
        positions = NEUTRAL.copy()
        print("S start, R reserve, I isolate" + ("" if reduced else ", 1/2/3 trim low/band/high, V verify"))
    game = Mission(reduced=reduced, snapshot=positions)
    muted = False
    last = time.monotonic()
    if sys.stdin.isatty():
        print("M mute/unmute, Q stop, Ctrl+C exit", flush=True)
    with keyboard() as key:
        while True:
            command = key()
            if command == "q":
                return
            if command == "m" and audio:
                muted = not muted
                audio.mute(muted)
                print("Muted" if muted else "Sound on")
            frame = stream.poll() if stream else None
            current = profile.map(frame) if frame else None
            now = time.monotonic()
            game.advance(now - last)
            last = now
            if current is not None:
                if current != positions:
                    print("Panel", current, flush=True)
                    game.snapshot(current)
                    positions = current
            elif not stream and command:
                role = {"s": "start", "r": "reserve_bus", "i": "drive_isolate",
                        "v": "verify"}.get(command)
                if role and role in ROLES[:3 if reduced else 5]:
                    positions[role] = not positions[role]
                    game.action(role, positions[role])
                elif not reduced and command in "123":
                    game.action("thermal_trim", {"1": 20, "2": 60, "3": 90}[command])
            show(game, audio, lines)
            time.sleep(.005)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    simulator = modes.add_parser("simulator", help="Interactive board, virtual by default")
    simulator.add_argument("--port", type=int, default=0, help="Local web port, automatically chosen by default")
    simulator.add_argument("--no-browser", action="store_true", help="Serve until Ctrl+C without opening a browser")
    simulator.add_argument("--allow-panel", action="store_true",
                           help="Offer commissioned Uno input in the simulator. Opening USB can reset the Uno.")
    simulator.add_argument("--confirm-isolated", action="store_true",
                           help="Confirm the secured low-voltage panel is isolated from machinery.")
    demo_args = modes.add_parser("demo", help="Fast scripted mission, no hardware")
    demo_args.add_argument("--fail", action="store_true")
    demo_args.add_argument("--wav", help="Render a new WAV file without speaker playback")
    mock = modes.add_parser("mock", help="Interactive keyboard game")
    live = modes.add_parser("play", help="Commissioned controller and speakers")
    modes.add_parser("check", help="Check saved audio and USB identities without playback or serial I/O")
    listen = modes.add_parser("monitor", help="Passively display recognized switch reports")
    listen.add_argument("--seconds", type=float, default=30)
    bind = modes.add_parser("commission", help="Learn labeled latching switches one at a time")
    bind.add_argument("--confirm-isolated", required=True, action="store_true")
    modes.add_parser("devices", help="List audio outputs and Uno ports")
    test = modes.add_parser("soundcheck", help="Short low-level spoken test")
    test.add_argument("--remember", action="store_true", help="Save an audibly confirmed output for boot")
    prep = modes.add_parser("prepare", help="Pre-render speech without playback")
    for mode in [demo_args, mock, bind, prep]:
        mode.add_argument("--reduced", action="store_true")
    for mode in [listen, bind, live]:
        mode.add_argument("--port", help="Default: auto-detect a single matching Uno")
    for mode in [mock, test, live]:
        mode.add_argument("--device", type=int, required=mode is test,
                          help="Audio output index from devices")
        default_gain = .06 if mode is test else (.12 if mode is mock else None)
        mode.add_argument("--gain", type=float, default=default_gain)
    args = parser.parse_args()
    print(f"UNTER DRUCK {VERSION} | KSS Kassandra | 01 Blackout")
    if args.mode == "simulator":
        from simulator.server import launch
        if args.allow_panel and not args.confirm_isolated:
            simulator.error("--allow-panel also requires --confirm-isolated")
        launch(args.port, not args.no_browser, allow_panel=args.allow_panel)
    elif args.mode == "devices":
        from serial.tools.list_ports import comports
        from hardware.uno import USB_ID
        print("Uno ports:", [p.device for p in comports() if (p.vid, p.pid) == USB_ID])
        print(player.devices())
    elif args.mode == "prepare":
        print(f"Ready: {len(player.prepare(args.reduced))} speech clips.")
    elif args.mode == "demo":
        if args.wav:
            with open(args.wav, "xb") as file, wave.open(file, "wb") as wav:
                demo(args.reduced, args.fail, wav)
        else:
            demo(args.reduced, args.fail)
    elif args.mode == "monitor":
        monitor(args.port, args.seconds)
    elif args.mode == "commission":
        commission(args.port, args.reduced)
    elif args.mode in ("play", "check"):
        if not PROFILE.exists():
            parser.error("No verified panel profile. Run commission first.")
        profile = Profile.load()
        device = find_uno(getattr(args, "port", None), profile.serial)
        if args.mode == "check" or args.device is None:
            output, gain = route.resolve()
        else:
            output, gain = args.device, .12
        if args.mode == "check":
            print(f"Matched {device.device} and output {output} at gain {gain}.")
            return
        if args.gain is not None:
            gain = args.gain
        with closing(player.Player(output, profile.reduced, gain)) as audio:
            with open_port(device) as link:
                run(profile.reduced, audio, Stream(link), profile)
    elif args.mode == "soundcheck":
        with closing(player.Player(args.device, gain=args.gain)) as audio:
            audio.emit("audio_test")
            until = time.monotonic() + 8
            while audio.busy() and audio.healthy() and time.monotonic() < until:
                time.sleep(.03)
            if not audio.healthy() or audio.busy():
                raise RuntimeError("Speaker stream failed or timed out")
            time.sleep(.2)
        if args.remember:
            if input("Heard the test clearly through the panel speakers? Type SAVE to remember: ") == "SAVE":
                route.remember(args.device, args.gain)
                print("Saved the output name and tested gain on this host.")
    elif args.mode == "mock":
        if not sys.stdin.isatty():
            parser.error("Use an interactive terminal for mock or run demo.")
        if args.device is None:
            run(args.reduced, None)
        else:
            with closing(player.Player(args.device, args.reduced, args.gain)) as audio:
                run(args.reduced, audio)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
    except (OSError, EOFError, ValueError, RuntimeError, KeyError, TypeError, ImportError) as exc:
        sys.exit(f"Stopped: {exc}")
