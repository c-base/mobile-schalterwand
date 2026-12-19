"""Input only. No panel commands or firmware uploads. Opening USB can reset an Uno."""
import re
import time

USB_ID = (0x2341, 0x0043)
BAUD = 115200
POSITION = re.compile(rb"SW([1-9]|1[0-2]): (Up|Down|Left or Right|Invalid)")
STATE = re.compile(rb"UD1 STATE ([-?01PB]{8}) ([01]) ([01]{4})")
POSITIONS = {"Up", "Down", "Left or Right"}


def find_uno(port=None, serial_number=None):
    from serial.tools.list_ports import comports

    devices = [d for d in comports() if (d.vid, d.pid) == USB_ID
               and (not port or d.device.casefold() == port.casefold())
               and (not serial_number or d.serial_number == serial_number)]
    if len(devices) != 1:
        raise ValueError("Expected one matching Uno (2341:0043). Check USB, port and profile.")
    return devices[0]


def open_port(device):
    import serial

    link = serial.Serial(port=None, baudrate=BAUD, timeout=0)
    link.port = device.device
    link.dtr = link.rts = False
    link.open()
    return link


class Decoder:
    """Parse CRLF records incrementally, dropping truncated or invalid lines."""

    def __init__(self):
        self.tail = b""
        self.bad_lines = 0

    def lines(self, chunk):
        *lines, self.tail = (self.tail + chunk).split(b"\n")
        if len(self.tail) > 64:
            self.tail = b"!"  # Reject until the next separator.
        for line in lines:
            yield line.removesuffix(b"\r")

    def feed(self, chunk):
        for line in self.lines(chunk):
            if STATE.fullmatch(line):
                continue  # Heartbeats can occur between any two SW records.
            match = POSITION.fullmatch(line)
            if match:
                yield int(match[1]), match[2].decode("ascii")
            else:
                self.bad_lines += 1


def monitor(port, seconds):
    device = find_uno(port)
    decoder = Decoder()
    print(f"{device.device} 115200 8N1 | listening for switch positions", flush=True)
    total = 0
    start = time.monotonic()
    heartbeat = start
    previous = {}
    with open_port(device) as link:
        while time.monotonic() - start < seconds:
            data = link.read(4096)
            total += len(data)
            for number, value in decoder.feed(data):
                if previous.get(number) != value or (number == 1 and time.monotonic() >= heartbeat):
                    print(f"{time.monotonic() - start:7.3f}s SW{number}: {value}", flush=True)
                    if number == 1:
                        heartbeat = time.monotonic() + 2
                previous[number] = value
            time.sleep(.01)
    print(f"{total} bytes, {decoder.bad_lines} invalid lines. Latest positions: {previous}")
