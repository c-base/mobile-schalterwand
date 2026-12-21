"use strict";
// Coordinates in reference/download.svg, relative to its brushed frame.
const panelLayout = {
  top: [104, 178, 250, 377, 454, 522],
  rows: [
    [104, 250, 378, 522],
    [104, 250, 378, 522],
    [104, 178, 454, 522],
  ],
  height: [136, 278, 348],
};
const roleNames = {
  start: "Start",
  reserve_bus: "Reserve bus",
  drive_isolate: "Drive isolate",
  thermal_trim: "Thermal trim",
  verify: "Verify",
  unused: "Spare",
};
const meterNames = {
  power: "Bus power",
  strain: "Core strain",
  capacity: "Reserve",
  trim: "Trim",
  time: "Time left",
  off: "Unwired",
  manual: "Manual",
};
const lampNames = ["Start", "Reserve", "Isolation", "Trim", "Verify", "Stable", "Fault", "Link"];
const pad = (n) => String(n).padStart(2, "0");
const clamp = (x) => Math.min(1, Math.max(0, x));
function place(element, x, y, width) {
  Object.assign(element.style, {
    left: (x - 4) / 6.32 + "%",
    top: (y - 4) / 4.02 + "%",
    width: width / 6.32 + "%",
  });
}
function label(el, name) {
  el.title = name;
  el.setAttribute("aria-label", name);
}
function tickmarks(detents, master = false) {
  const count = detents || 21,
    span = master || !detents ? 270 : detents === 2 ? 90 : detents === 3 ? 120 : detents === 4 ? 270 : 260;
  let marks = "";
  for (let i = 0; i < count; i++) {
    const a = span * (i / (count - 1) - (master || !detents ? 0.5 : 0));
    const major = detents || i % 5 === 0;
    marks += `<path transform="rotate(${a} 50 50)" d="M50 10v${major ? 8 : 4.5}" stroke-width="${major ? 2.45 : 1.35}"/>`;
  }
  return `<svg class="marks" viewBox="0 0 100 100" aria-hidden="true" stroke="#382f21">${marks}</svg>`;
}
function buildKnob(el, master = false) {
  el.innerHTML = `<div class="bakelite"></div><div class="scale"></div><div class="hub"></div>
    <div class="handle"><i></i></div>`;
  if (master) el.querySelector(".scale").innerHTML = tickmarks(0, true);
  el.setAttribute("role", "slider");
  el.tabIndex = 0;
  el.setAttribute("aria-valuemin", "0");
  el.setAttribute("aria-valuemax", "100");
}
function angle(r) {
  return r.detents === 0
    ? 270 * r.value - 135
    : (r.detents === 2 ? 90 : r.detents === 3 ? 120 : r.detents === 4 ? 270 : 260) * r.value;
}
function instrument(m, mode) {
  const dark = m.id === "M03";
  if (mode === "mark") {
    return dark
      ? '<div class="louvres"></div>'
      : `<svg viewBox="0 0 100 100" aria-hidden="true"><path d="${m.id === "M01" ? "M9 65 30 39 50 62 70 39 91 65" : "M9 39 30 65 50 42 70 65 91 39"}" fill="none" stroke="#29271f" stroke-width="10" stroke-linejoin="miter"/></svg>`;
  }
  if (m.source === "off") return "";
  let ticks = "";
  for (let i = 0; i <= 20; i++)
    ticks += `<path d="M50 11v${i % 5 === 0 ? 10 : 5}" transform="rotate(${i * 4.8 - 48} 50 70)" stroke-width="${i % 5 === 0 ? 2 : 1}"/>`;
  return `<svg viewBox="0 0 100 100" aria-hidden="true">
     <g stroke="currentColor" fill="none"><path d="M6 30 A59 59 0 0 1 94 30"/>${ticks}</g>
     <path class="needle" d="M48 72 50 11 52 72Z" fill="${dark ? "#ffbf6e" : "#ac2515"}"/>
     <circle cx="50" cy="70" r="5" fill="currentColor"/>
     <text x="50" y="95" text-anchor="middle" fill="currentColor" font-family="Consolas,monospace" font-size="21" font-weight="bold"></text></svg>`;
}
function buildPanel() {
  const face = $(".face");
  for (const x of [30, 610])
    for (const y of [30, 205, 376]) {
      const bolt = document.createElement("i");
      bolt.className = "bolt";
      bolt.style.setProperty("--twist", ((x * 17 + y * 7) % 180) + "deg");
      place(bolt, x, y, 8);
      face.append(bolt);
    }
  panelLayout.top.forEach((x, i) => {
    const el = document.createElement("button"),
      speaker = i === 0 || i === 5;
    el.id = speaker ? (i === 0 ? "SPK_L" : "SPK_R") : "M" + pad(i);
    el.className = speaker ? "speaker" : "meter";
    place(el, x, 66, 44);
    el.innerHTML =
      (speaker ? '<i class="grille"></i>' : '<div class="window"></div>') + `<small>${el.id}</small>`;
    if (speaker) {
      label(el, el.id + " · Test " + (i ? "right" : "left") + " channel");
      el.onclick = () => testSpeaker(el.id);
    } else el.onclick = () => openTools("Instruments", el.id);
    $(".instruments").append(el);
  });
  lampNames.forEach((name, i) => {
    const lamp = document.createElement("button");
    lamp.id = "L" + pad(i + 1);
    lamp.className = "lamp";
    place(lamp, 67 + 72 * i, 207, 27);
    lamp.innerHTML = `<div class="lens"><i></i></div><small>${lamp.id}</small>`;
    lamp.onclick = () => openTools("Lamps", lamp.id);
    $(".lamps").append(lamp);
  });
  panelLayout.rows.forEach((xs, row) =>
    xs.forEach((x, col) => {
      const i = row * 4 + col,
        el = document.createElement("div");
      el.className = "control";
      el.id = "R" + pad(i + 1);
      place(el, x, panelLayout.height[row], 52);
      el.innerHTML = `<div class="dial"></div><button class="tag" tabindex="-1"><small>${el.id}</small><b></b></button>`;
      const knob = el.querySelector(".dial");
      buildKnob(knob);
      bindDial(knob, i);
      el.querySelector(".tag").onclick = () => stepDial(i);
      el.oncontextmenu = (e) => {
        e.preventDefault();
        if (current?.source === "watch") return;
        openTools("Selectors", el.id);
      };
      document.querySelectorAll(".bank")[row].append(el);
    }),
  );
  buildKnob($("#masterDial"), true);
  bindDial($("#masterDial"), -1);
  label($("#masterDial"), "Master volume · Drag, scroll or use arrow keys");
}
// A dial accepts clicks, drag in two axes, wheel, or keyboard. Keep the final
// value when a pointer moves faster than the local server can answer.
const dragging = new Set();
function bindDial(el, index) {
  const master = index < 0;
  const read = () => (master ? audio.volume / 100 : current.rotaries[index].value);
  const step = () => (master ? 0.01 : 1 / ((current.rotaries[index].detents || 101) - 1));
  const blocked = () => !master && (!current || current.paused || current.source !== "virtual");
  const change = (v) => {
    if (blocked()) return;
    if (master) changeVolume(Math.round(clamp(v) * 100));
    else queueMove("rotate", current.rotaries[index].id, clamp(v));
  };
  let origin = null,
    dragged = false;
  el.onpointerdown = (e) => {
    if (blocked() || e.button !== 0 || !e.isPrimary) return;
    const box = el.getBoundingClientRect();
    origin = { x: e.clientX, y: e.clientY, value: read(), range: Math.max(box.width * 1.35, 85) };
    dragged = false;
    el.setPointerCapture(e.pointerId);
    el.focus({ preventScroll: true });
  };
  el.onpointermove = (e) => {
    if (!origin || !el.hasPointerCapture(e.pointerId)) return;
    const d = e.clientX - origin.x + origin.y - e.clientY;
    if (!dragged && Math.abs(d) < 4) return;
    dragged = true;
    dragging.add(index);
    const v = clamp(origin.value + d / origin.range);
    if (!master) {
      const r = current.rotaries[index],
        n = r.detents - 1;
      el.style.setProperty("--angle", angle({ ...r, value: n > 0 ? Math.round(v * n) / n : v }) + "deg");
    }
    change(v);
  };
  el.onlostpointercapture = el.onpointercancel = () => {
    origin = null;
    dragging.delete(index);
  };
  el.onclick = (e) => {
    if (blocked() || (dragged && e.detail)) return;
    if (!master) return stepDial(index);
    const b = el.getBoundingClientRect();
    const x = e.clientX - b.left - b.width / 2,
      y = e.clientY - b.top - b.height / 2;
    if (Math.hypot(x, y) < b.width * 0.12 || !e.detail) return $("#sound").click();
    change(0.5 + (Math.atan2(x, -y) * 180) / Math.PI / 270);
  };
  el.onkeydown = (e) => {
    if (blocked()) return;
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      return master ? $("#sound").click() : stepDial(index);
    }
    const plus = ["ArrowUp", "ArrowRight"].includes(e.key),
      minus = ["ArrowLeft", "ArrowDown"].includes(e.key);
    if (!plus && !minus && e.key !== "Home" && e.key !== "End") return;
    e.preventDefault();
    change(plus ? read() + step() : minus ? read() - step() : Number(e.key === "End"));
  };
  el.addEventListener(
    "wheel",
    (e) => {
      if (blocked() || e.ctrlKey || !e.deltaY) return;
      e.preventDefault();
      change(read() - Math.sign(e.deltaY) * (master ? 0.03 : step()));
    },
    { passive: false },
  );
}
function stepDial(index) {
  if (current?.source === "virtual" && !current.paused) command("switch", index + 1);
}
function positionText(r, pos) {
  if (r.role === "unused") return pos === "Left or Right" ? "Middle" : pos;
  if (r.role === "thermal_trim") return { Down: "Low", "Left or Right": "Band", Up: "High" }[pos];
  return pos === "Up" ? "On" : "Off";
}
function paintPanel(s, previous) {
  const watch = s.source === "watch";
  for (const el of document.querySelectorAll(".meter, .lamp")) el.disabled = watch;
  s.rotaries.forEach((r, i) => {
    const node = $("#" + r.id),
      knob = node.querySelector(".dial");
    const role = r.role === "unused" ? "" : roleNames[r.role],
      pos = positionText(r, s.positions[i]);
    if (watch) return paintChannel(node, knob, s, i);
    if (previous?.source === "watch" || previous?.rotaries[i].detents !== r.detents)
      knob.querySelector(".scale").innerHTML = tickmarks(r.detents);
    text(node.querySelector("small"), r.id);
    const selected = s.active === i + 1,
      fixed = s.paused || s.source === "physical";
    node.classList.toggle("target", selected);
    if (!dragging.has(i)) knob.style.setProperty("--angle", angle(r) + "deg");
    knob.setAttribute("aria-disabled", fixed);
    knob.setAttribute("aria-valuenow", Math.round(r.value * 100));
    knob.setAttribute("aria-valuetext", pos + " · " + Math.round(r.value * 100) + "%");
    label(knob, `${r.id} · ${role || "Spare"} · ${pos}${r.location ? " · " + r.location : ""}`);
    node.querySelector(".tag").disabled = fixed;
    text(node.querySelector("b"), role);
  });
  s.lamps.forEach((l, i) => {
    const node = $("#" + l.id);
    node.style.setProperty("--light", l.lit ? l.brightness / 100 : 0);
    node.classList.toggle("blinking", l.blinking);
    node.classList.toggle("unreported", watch && !l.report);
    if (watch) return label(node, l.id + " · " + (l.report ? "Reported " + l.report : "No lamp telemetry"));
    label(
      node,
      `${l.id} · ${lampNames[i]} · ${l.blinking ? "Blinking" : l.lit ? "On" : "Off"} · ${l.brightness}%`,
    );
  });
  s.meters.forEach((m, i) => {
    const node = $("#" + m.id),
      glass = node.querySelector(".window"),
      mode = m.source === "off" ? "mark" : "meter";
    if (node.dataset.mode !== mode || m.source !== previous?.meters[i].source) {
      glass.innerHTML = instrument(m, mode);
      node.dataset.mode = mode;
    }
    if (glass.querySelector(".needle")) {
      glass.querySelector(".needle").style.transform = "rotate(" + (m.value * 0.96 - 48) + "deg)";
      text(glass.querySelector("text"), Math.round(m.value) + "%");
    }
    label(node, m.id + " · " + meterNames[m.source] + (m.source === "off" ? "" : " · " + m.value + "%"));
  });
}
