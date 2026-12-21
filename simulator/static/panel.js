"use strict";
const $ = (sel) => document.querySelector(sel);
const audio = new BoardAudio();
const phaseNames = {
  IDLE: "Standby",
  ORIENTATION: "Briefing",
  TRANSFER: "Power transfer",
  ISOLATE: "Drive isolation",
  REGULATE: "Thermal control",
  VERIFY: "Verification",
  CHECK: "Stabilizing",
  WIN: "Crew safe",
  FAIL: "Containment lost",
  RESET: "Reset required",
  OFFLINE: "Disconnected",
};
let current, notice, clockFace;
function toast(message) {
  text($("#toast"), message);
  clearTimeout(notice);
  notice = setTimeout(() => text($("#toast"), ""), 3000);
}
function text(node, value) {
  if (node.textContent !== value) node.textContent = value;
}
function icon(button, name, caption) {
  $(button + " use").setAttribute("href", "#" + name);
  text($(button + " span"), caption);
}
function renderTime(seconds) {
  const next = seconds === null ? "--:--" : pad(Math.floor(seconds / 60)) + ":" + pad(seconds % 60);
  if (clockFace === next) return;
  clockFace = next;
  // Six-sided segments, in clockwise order from the top, then the center.
  const digits = ["abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgecd", "abc", "abcdefg", "abcdfg"];
  $("#clock").setAttribute("aria-label", next);
  $("#clock").innerHTML = Array.from(next, (d) => {
    if (d === ":") return '<svg viewBox="0 0 10 92"><path class="on" d="M1 24h8v9H1zM1 58h8v9H1z"/></svg>';
    const on = d === "-" ? "g" : digits[+d];
    const horizontal = "M5 4 9 0H43L47 4 43 8H9Z";
    const vertical = "M48 5 52 9V41L48 45 44 41V9Z";
    const parts = [
      [horizontal, 0, 0],
      [vertical, 0, 0],
      [vertical, 0, 42],
      [horizontal, 0, 84],
      [vertical, -44, 42],
      [vertical, -44, 0],
      [horizontal, 0, 42],
    ];
    return (
      '<svg viewBox="0 0 52 92">' +
      parts
        .map(
          ([path, x, y], i) =>
            `<path class="${on.includes("abcdefg"[i]) ? "on" : ""}" transform="translate(${x} ${y})" d="${path}"/>`,
        )
        .join("") +
      "</svg>"
    );
  }).join("");
}
function draw(s) {
  const old = current,
    live = s.source !== "virtual";
  current = s;
  showActivity(s);
  if (s.source === "watch") {
    paintPanel(s, old);
    audio.update(s);
    return;
  }
  renderTime(s.connected ? s.remaining : null);
  text($("#phase"), s.paused ? "Paused" : phaseNames[s.phase]);
  text($("#countdown"), s.connected && !s.paused && s.countdown ? s.countdown + " s" : "");
  text($("#message"), s.message);
  $(".phase").classList.toggle("warning", !s.connected || s.phase === "FAIL");
  if (s.paused !== old?.paused)
    icon("#pauseButton", s.paused ? "play" : "pause", s.paused ? "Resume" : "Pause");
  $("#pauseButton").disabled = live || !s.connected;
  $("#resetButton").disabled = live;
  for (const b of document.querySelectorAll("[data-speed]")) {
    b.setAttribute("aria-pressed", Number(b.dataset.speed) === s.speed);
    b.disabled = live;
  }
  text($("#port span"), s.connected ? (live ? "Physical Uno" : "Virtual Uno") : "Disconnected");
  $("#port").classList.toggle("down", !s.connected);
  paintPanel(s, old);
  if (!$("#diagnostics").hidden) drawTools(s);
  audio.update(s);
}
// Send commands in order. Coalesce only intermediate drag samples.
let pending = Promise.resolve(),
  polling = false;
function command(action, value, position) {
  pending = pending
    .then(async () => {
      let s;
      try {
        const r = await fetch("/board", {
          signal: AbortSignal.timeout(4000),
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action, value, position }),
        });
        if (r.status === 400) return toast("Command unavailable for this input mode.");
        if (!r.ok) throw Error("Offline");
        s = await r.json();
      } catch {
        audio.disable();
        if (current?.source === "watch") {
          draw({ ...current, connected: false, usbOpen: false, positions: Array(12).fill(null),
            panelError: "Server offline. Reopen the simulator and keep its terminal open." });
        }
        text($("#phase"), "Server offline");
        text($("#message"), "Restart Board Simulator to reconnect.");
        $("#port").classList.add("down");
        text($("#port span"), "Offline");
        return;
      }
      draw(s);
    })
    .catch((error) => {
      console.error(error);
      toast("Panel display error. Reload the page.");
    });
  return pending;
}
const queued = new Map();
async function queueMove(action, id, position) {
  const busy = queued.has(id);
  queued.set(id, position);
  if (busy) return;
  do {
    const next = queued.get(id);
    queued.set(id, null);
    await command(action, id, next);
  } while (queued.get(id) !== null);
  queued.delete(id);
}
function volumeUI() {
  text($("#percentage"), audio.volume + "%");
  $("#masterDial").style.setProperty("--angle", audio.volume * 2.7 - 135 + "deg");
  $("#masterDial").setAttribute("aria-valuenow", audio.volume);
  $("#masterDial").setAttribute("aria-valuetext", audio.volume + "%" + (audio.muted ? ", muted" : ""));
  $("#sound").setAttribute("aria-pressed", audio.muted);
  icon("#sound", audio.muted ? "muted" : "volume", audio.muted ? "Unmute" : "Mute");
}
function enableSound() {
  if (!audio.muted && audio.ctx?.state !== "running")
    audio.enable().catch(() => toast("Audio unavailable in this browser."));
}
function changeVolume(n) {
  audio.setVolume(n);
  volumeUI();
  enableSound();
}
async function testSpeaker(id) {
  if (current?.source === "watch" && $("#testRoute").value === "jack") {
    if (!audio.gain) return toast("Unmute and raise master volume to test.");
    if (testingJack) return;
    testingJack = true;
    const node = $("#" + id);
    node.classList.add("testing");
    try {
      const response = await fetch("/jack", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ channel: id, volume: audio.volume, muted: audio.muted }),
        signal: AbortSignal.timeout(4000),
      });
      if (!response.ok) throw Error();
      toast("Pi playback finished. Listen for the selected channel at the 3.5 mm jack.");
    } catch {
      toast("Pi jack test failed. Check the SSH window and ALSA device.");
    } finally {
      testingJack = false;
      node.classList.remove("testing");
    }
    return;
  }
  try {
    if (await audio.test(id)) {
      const node = $("#" + id);
      node.classList.add("testing");
      setTimeout(() => node.classList.remove("testing"), 660);
      return;
    }
  } catch {
    return toast("Audio unavailable in this browser.");
  }
  toast(
    !audio.gain
      ? "Unmute and raise master volume to test."
      : "Resume the simulation or wait for the test to finish.",
  );
}
let testingJack = false;
buildPanel();
setupTools();
setupActivity();
audio.restore().then(volumeUI);
$("#sound").onclick = () => {
  audio.setMuted(!audio.muted);
  volumeUI();
  enableSound();
};
$("#pauseButton").onclick = () => command("pause");
$("#resetButton").onclick = () => command("reset");
for (const b of document.querySelectorAll("[data-speed]"))
  b.onclick = () => command("speed", +b.dataset.speed);
$("#help").onclick = () => $("#manual").showModal();
$("#manual [data-close]").onclick = () => $("#manual").close();
document.addEventListener("click", (e) => {
  if (current?.source !== "watch" && e.target.closest(".control") && !current?.paused) enableSound();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !$("#manual").open) closeTools();
  if (e.ctrlKey || e.metaKey || e.altKey || e.repeat || $("dialog[open]") || e.target.matches("select,input"))
    return;
  const key = e.key.toLowerCase(),
    role = { s: "start", r: "reserve_bus", i: "drive_isolate", v: "verify" }[key];
  if (key === "m") $("#sound").click();
  if (key === "p" && current?.source === "virtual") $("#pauseButton").click();
  if (key === "?" && current?.source !== "watch") $("#help").click();
  if (!current || current.paused || current.source !== "virtual") return;
  const idx = current.rotaries.findIndex((r) => r.role === role);
  if (idx >= 0) {
    enableSound();
    stepDial(idx);
  }
  if (["1", "2", "3"].includes(key) && !current.reduced) {
    const trim = current.rotaries.find((r) => r.role === "thermal_trim");
    command("rotate", trim.id, trim.detents === 2 ? Math.min(+key - 1, 1) : (+key - 1) / 2);
  }
});
command("poll").then(() => {
  if (location.hash === "#watch" && current?.source === "virtual") {
    history.replaceState(null, "", location.pathname);
    $("#watch").click();
  }
});
setInterval(async () => {
  if (polling) return;
  polling = true;
  await command("poll");
  polling = false;
}, 100);
