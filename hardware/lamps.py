"""Supervised UD1 console. One exclusive serial connection for the entire test."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import time

from hardware.uno import STATE, find_uno, open_port


REQUEST = re.compile(r"STATUS|STOP|(?:PULSE|OFF|ON|BLINK) [1-8]")
MAP = Path(__file__).resolve().parents[1] / "simulator/static/panel-map.json"


def front_order():
    lamps = json.loads(MAP.read_text(encoding="utf-8"))["lamps"]
    channels = [lamps[f"L{i:02}"]["channel"] for i in range(1, 9)]
    if any(type(n) is not int for n in channels) or sorted(channels) != list(range(1, 9)):
        raise ValueError("Incomplete panel lamp map")
    return channels


class Controller:
    def __init__(self, link):
        self.link = link
        self.link.timeout = .15
        self.link.write_timeout = .5
        self.ready = self.read_state(5)

    def read_state(self, timeout, ack=None):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            line = self.link.read_until(b"\n", 64)
            if not line.endswith(b"\n"):
                continue
            line = line.rstrip(b"\r\n")
            if line.startswith(b"UD1 ERR "):
                raise ValueError(line.decode("ascii"))
            if ack is not None:
                if line == ack:
                    ack = None
                continue
            if STATE.fullmatch(line):
                return line.decode("ascii")
        raise TimeoutError("Missing UD1 identification or command reply")

    def request(self, command):
        if not REQUEST.fullmatch(command):
            raise ValueError("Invalid UD1 command")
        parts = command.split()
        if len(parts) == 1:
            ack = command
        else:
            verb, channel = parts
            code = {"PULSE": "P", "OFF": "0", "ON": "1", "BLINK": "B"}[verb]
            ack = f"{channel} {code}"
        payload = f"UD1 {command}\n".encode("ascii")
        if self.link.write(payload) != len(payload):
            raise ConnectionError("Short serial write")
        return self.read_state(1, f"UD1 OK {ack}".encode("ascii"))

    def pulse(self, channel):
        state = self.request(f"PULSE {channel}")
        if state.split()[2][channel - 1] != "P":
            raise ConnectionError("Missing pulse acknowledgement")
        after = self.read_state(1)
        if any(c not in "0-" for c in after.split()[2]):
            raise ConnectionError("Lamp did not return to idle")
        return state, after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True, help="Exact USB serial number")
    parser.add_argument("--bench", action="store_true", help="Allow supervised output tests")
    args = parser.parse_args()
    if not args.serial.strip():
        parser.error("USB serial required")
    with closing(open_port(find_uno(serial_number=args.serial))) as link:
        board = Controller(link)
        print(board.request("STATUS"))
        if not args.bench:
            return
        channels = front_order()
        print("FRONT 1..8 counts from the left. SWEEP goes left to right. PULSE uses a raw channel.")
        print("Also available: STOP, STATUS, OFF n, ON n, BLINK n, QUIT. Ctrl+C stops a sweep.")
        changed = False
        try:
            while True:
                cmd = input("UD1> ").strip().upper()
                if cmd == "QUIT":
                    break
                try:
                    if cmd == "SWEEP" or re.fullmatch("FRONT [1-8]", cmd):
                        changed = True
                        print(board.request("STOP"))
                        targets = range(8) if cmd == "SWEEP" else [int(cmd[-1]) - 1]
                        for i in targets:
                            print(f"L{i+1:02} via channel {channels[i]}", flush=True)
                            print(*board.pulse(channels[i]), sep="\n", flush=True)
                            time.sleep(2)
                        continue
                    if cmd != "STATUS" and REQUEST.fullmatch(cmd):
                        changed = True
                    if re.fullmatch("PULSE [1-8]", cmd):
                        print(*board.pulse(int(cmd[-1])), sep="\n")
                    else:
                        print(board.request(cmd))
                except ValueError as exc:
                    print(exc)
        finally:
            if changed:
                print(board.request("STOP"))


if __name__ == "__main__":
    main()
