"""Optional receive-only input for the local simulator. Outputs stay virtual."""
from contextlib import closing
import threading

from core.mission import Mission
from hardware.panel import Profile, Stream
from hardware.uno import find_uno, open_port
from simulator.activity import Activity
from simulator.board import Board
from simulator.panel import SELECTOR, UNUSED


class PanelSession:
    """Keep simulated calibration separate from the commissioned Uno profile.

    The server serializes requests. A single worker polls more often than the
    browser so that Stream can reject a genuine serial backlog even at 20 Hz.
    """

    def __init__(self, board, allowed=False):
        self.board = self.virtual = board
        self.allowed = allowed
        self.error = ""
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None
        self.activity = None

    @property
    def physical(self):
        return self.board is not self.virtual

    @property
    def reduced(self):
        return self.board.reduced

    @property
    def lines(self):
        return self.board.lines

    def control(self, action, value=None, position=None):
        if action == "source":
            if value == "virtual":
                if self.physical:
                    self.close()
                    self.activity = None
                    self.virtual.generation = self.board.generation
                    self.board = self.virtual
                    self.board.reset()
                    self.error = ""
            elif value == "watch" and position == "confirm-isolated":
                if not self.physical or (self.activity and self.error):
                    self.close()
                    self._watch()
                else:
                    raise ValueError("Disconnect the current panel first")
            elif value == "physical" and self.allowed and not self.activity:
                if not self.physical or self.error:
                    self.close()
                    self._connect()
            else:
                raise ValueError("Panel input not available")
        elif not self.physical:
            self.board.control(action, value, position)
        else:
            with self._lock:
                if action == "poll":
                    self._heartbeat = self.board.clock()
                elif not self.activity and action in ("lamp", "meter"):
                    self.board.panel.configure(action, value, position)
                else:
                    raise ValueError("Switch back to virtual input to edit the controls")

    def state(self):
        with self._lock:
            state = self.board.state()
            state.update(source="physical" if self.physical else "virtual",
                         liveAllowed=self.allowed, panelError=self.error)
            if self.activity:
                return self.activity.display(state, self.board.clock(), self.error)
            if self.physical:
                if not self.board.connected:
                    state["message"] = self.error or "Waiting for two matching reports. Hold switches still."
                for binding in self._bindings.values():
                    state["rotaries"][binding["id"] - 1]["location"] = binding["location"]
            return state

    def close(self):
        if self._thread is not None:
            self._stop.set()
            self._thread.join()
            self._thread = None

    def _watch(self):
        self.error = ""
        self._stop.clear()
        self.activity = Activity(self.virtual.clock())
        self.board = Board(self.virtual.clock)
        self.board.generation = self.virtual.generation + 1
        self.board.connected = False
        try:
            device = find_uno()
            self.activity.port = device.device
            link = open_port(device)
        except ImportError:
            self.error = "Install pyserial in the simulator's Python environment."
            return
        except (OSError, ValueError) as exc:
            self.error = str(exc)
            return
        self._start_reader(link, None)

    def _listen(self, link):
        # A legacy controller may only send events on a switch change. Silence
        # is diagnostic information, not a reason to close a healthy port.
        activity = self.activity
        next_status = activity.started + 10
        print(f"Watching {activity.port} at 115200 baud. Move a switch now.", flush=True)
        while not self._stop.wait(.01):
            chunk = link.read(4096)
            with self._lock:
                now = self.board.clock()
                if now - self._heartbeat > 3:
                    raise ConnectionError("Browser stopped polling. Reconnect to listen.")
                count = activity.count
                if chunk:
                    activity.feed(chunk, now)
                if now >= next_status or (not count and activity.count):
                    print(f"USB {activity.port} after {int(now - activity.started)}s | "
                          f"{activity.bytes_read} bytes, {activity.count} switch records, "
                          f"{activity.decoder.bad_lines} rejected, {activity.changes} changes", flush=True)
                    next_status = now + 10

    def _connect(self):
        self.error = ""
        self._bindings = {}
        self._stop.clear()
        live = Board(self.virtual.clock)
        live.generation = self.board.generation + 1
        live.panel.lamps = self.virtual.panel.lamps
        live.panel.meters = self.virtual.panel.meters
        self.board = live
        live.connected = False
        live.frame = ""
        try:
            profile = Profile.load()
            if not isinstance(profile.serial, str) or not profile.serial.strip():
                raise ValueError("Missing serial number")
            if any(not isinstance(item["positions"], (list, tuple)) for item in profile.inputs.values()):
                raise ValueError("Unordered contacts")
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self.error = "Missing or invalid panel profile. Commission the Uno first."
            return
        self._bindings = profile.inputs
        for r in live.panel.rotaries:
            r.binding = UNUSED
        for role, binding in profile.inputs.items():
            live.panel.rotaries[binding["id"] - 1].binding = role
        live.reduced = profile.reduced
        live.reset()
        live.connected = False
        live.frame = ""
        try:
            device = find_uno(serial_number=profile.serial)
            link = open_port(device)
        except (OSError, ValueError, ImportError) as exc:
            self.error = f"Cannot open the commissioned Uno. {exc}"
            return
        self._start_reader(link, profile)

    def _start_reader(self, link, profile):
        self._heartbeat = self.board.clock()
        reader = threading.Thread(target=self._receive, args=(link, profile), daemon=True)
        try:
            reader.start()
        except RuntimeError as exc:
            link.close()
            self.error = f"Cannot start panel reader. {exc}"
        else:
            self._thread = reader

    def _receive(self, link, profile):
        board = self.board
        reason = "Panel reader stopped. Reconnect for a fresh scan."
        try:
            with closing(link):
                if profile is None:
                    self._listen(link)
                    return
                stream = Stream(link)
                previous = None
                started = board.clock()
                while not self._stop.wait(.005):
                    report = stream.poll()
                    with self._lock:
                        now = board.clock()
                        if now - self._heartbeat > 3:
                            raise ConnectionError("Browser stopped polling. Reconnect for a fresh scan.")
                        if not board.connected:
                            if now - started > 40:
                                raise ConnectionError("Switches not stable. Hold still and reconnect.")
                            if report is None:
                                continue
                            if report != previous:
                                previous = report
                                continue
                        else:
                            board.advance()
                        if report is not None:
                            self._snapshot(profile, report)
        except (OSError, ValueError, RuntimeError) as exc:
            reason = str(exc) or reason
        finally:
            with self._lock:
                self.error = reason
                board.connected = False
                board.generation += 1
                board.frame = ""

    def _snapshot(self, profile, report):
        board = self.board
        mapped = profile.map(report)
        for n, rotary in enumerate(board.panel.rotaries, 1):
            contacts = (SELECTOR if rotary.role == UNUSED
                        else profile.inputs[rotary.role]["positions"])
            if report[n] in contacts:
                value = contacts.index(report[n]) / (len(contacts) - 1)
                if value != rotary.value:
                    rotary.rotate(value)
                    board.panel.log(rotary.id, report[n])
        board.frame = "".join(f"SW{i}: {report[i]}\r\n" for i in range(1, 13))
        board.mapped = mapped
        if board.connected:
            board.apply_snapshot(mapped)
        else:
            # Never synthesize START or VERIFY from a held latch on connection.
            board.game = Mission(reduced=profile.reduced, snapshot=mapped)
            board.connected = True
            board.last = board.clock()
