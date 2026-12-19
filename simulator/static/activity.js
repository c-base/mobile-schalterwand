"use strict";
// UI-only permutations keep the physical SW numbers and game bindings intact.
const channels = Array.from({ length: 12 }, (_, i) => i + 1);
let layout = channels.slice();
let referenceMap, rearView = false;
const rotaryID = i => "R" + pad(i + 1);
const stopCounts = Array(12).fill(4);
let mapChosen = false;

function applyDisplayMap(map) {
  const entries = channels.map((n, i) => map.rotaries[rotaryID(i)]);
  if (map.format !== "unter-druck-display-1" ||
      !channels.every(n => entries.some(e => e.sw === n)) ||
      !entries.every(e => e.detents === null ||
        (Number.isInteger(e.detents) && e.detents >= 2 && e.detents <= 255))) {
    throw new Error("Invalid display map");
  }
  layout = entries.map(e => e.sw);
  mapChosen = true;
  entries.forEach((e, i) => stopCounts[i] = e.detents);
}

function refreshMap() {
  const order = row => rearView ? row.slice().reverse() : row;
  const rows = referenceMap.rowsFromFront.map(order);
  text($("#topMap"), rows[0].join("   ·   "));
  $("#frontMap").setAttribute("aria-pressed", !rearView);
  $("#rearMap").setAttribute("aria-pressed", rearView);
  const match = layout.every((n, i) => n === referenceMap.rotaries[rotaryID(i)].sw);
  text($("#mapNote"), (rearView ? "Rear view · right and left reversed. " : "Front view · player’s left to right. ") +
    (match ? "Panel channel order." : "Custom display assignments."));
  for (const [i, n] of layout.entries()) {
    const el = $("#slot" + i);
    el.querySelector("select").value = n;
    text(el.querySelector("code"), referenceMap.legacyContacts["SW" + n]);
    el.querySelector("input").value = stopCounts[i] ?? "";
    el.style.order = rows.flat().indexOf(rotaryID(i));
  }
  $("#lampMap").style.order = rows.flat().indexOf(rows[2][0]);
  $("#lampMap").innerHTML = rows[2].map(id =>
    `<span class="${referenceMap.lamps[id].lens}" id="map${id}">${id}<small>CH${referenceMap.lamps[id].channel}</small><strong>?</strong></span>`).join("");
  if (current) draw(current);
}

function paintMap(s) {
  if (!$("#mapping").open) return;
  const watch = s.source === "watch";
  layout.forEach((n, i) => {
    const sample = watch ? s.rotaries[n - 1] : null;
    text($("#slot" + i + " output"), sample ?
      (sample.clockPosition || shortPosition(s.positions[n - 1])) + " · Raw " + shortPosition(s.positions[n-1]) +
        " · Seen " + (sample.observed.map(shortPosition).join(", ") || "—") :
      "No live input");
  });
  for (const lamp of s.lamps) text($("#map" + lamp.id + " strong"), watch && lamp.report || "?");
  if (!watch) text($("#lastMoved"), "Offline map · Watch board to see live readings.");
}
function setupActivity() {
  function listen() {
    if (!confirm(
      "Listen to the single Arduino Uno connected to the simulator host? Opening USB may reset it. " +
      "Confirm the panel is isolated from machinery and safe to reset. This ends the current round.",
    )) return;
    if (!$("#diagnostics").hidden) closeTools();
    command("source", "watch", "confirm-isolated");
  }
  $("#watch").onclick = () => current?.source === "watch" ? command("source", "virtual") : listen();
  $("#retryWatch").onclick = listen;
  $("#mapBoard").onclick = $("#inspectMap").onclick = async () => {
    try {
      referenceMap ??= await (await fetch("/panel-map.json")).json();
      if (!mapChosen) applyDisplayMap(referenceMap);
      $("#mapping").showModal();
      refreshMap();
    } catch {
      toast("Panel map unavailable.");
    }
  };
  $("#mapping [data-close]").onclick = () => $("#mapping").close();
  $("#assignments").innerHTML = channels.map((n,i) =>
    `<label id="slot${i}"><strong>R${pad(n)}</strong><select aria-label="R${pad(n)} channel">${channels.map(sw => `<option value="${sw}">SW${sw}</option>`).join("")}</select>
      <code></code><span>Stops <input aria-label="R${pad(n)} stops" type="number" min="2" max="255" placeholder="?"></span><output></output></label>`
  ).join("") + '<div id="lampMap"></div>';
  $("#frontMap").onclick = () => { rearView = false; refreshMap(); };
  $("#rearMap").onclick = () => { rearView = true; refreshMap(); };
  $("#photoMap").onclick = () => {
    layout = channels.map((n, i) => referenceMap.rotaries[rotaryID(i)].sw);
    refreshMap();
  };
  $("#saveMap").onclick = () => {
    const map = structuredClone(referenceMap);
    map.source = "Operator display assignments. No output authority.";
    const patterns = Object.fromEntries(Object.values(referenceMap.rotaries).map(r => [r.sw, r.pattern]));
    layout.forEach((sw, i) => map.rotaries[rotaryID(i)] = {sw, detents: stopCounts[i], pattern: patterns[sw]});
    const a = document.createElement("a");
    a.download = "unter-druck-display.json";
    a.href = URL.createObjectURL(new Blob([JSON.stringify(map, null, 2)], {type:"application/json"}));
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  };
  $("#loadMap").onclick = () => $("#mapFile").click();
  $("#mapFile").onchange = async e => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      if (file.size > 65536) throw new Error();
      applyDisplayMap(JSON.parse(await file.text()));
      refreshMap();
      text($("#mapStatus"), "Loaded channels and stop counts for this tab.");
    } catch {
      text($("#mapStatus"), "Invalid display map. Check channels and stops.");
    }
    e.target.value = "";
  };
  document.querySelectorAll("#assignments input").forEach((el, i) => {
    el.onchange = () => {
      if (el.checkValidity()) stopCounts[i] = el.value ? el.valueAsNumber : null;
      else {
        el.value = stopCounts[i] ?? "";
        text($("#mapStatus"), "Enter a whole number of stops from 2 to 255 or leave blank.");
      }
    };
  });
  document.querySelectorAll("#assignments select").forEach((el, i) => {
    el.onchange = () => {
      const other = layout.indexOf(+el.value);
      [layout[i], layout[other]] = [layout[other], layout[i]];
      refreshMap();
    };
  });
  $("#clearMap").onclick = () => {
    layout = channels.slice();
    refreshMap();
  };
}
function showActivity(s) {
  if (!mapChosen && s.channelOrder) {
    layout = s.channelOrder.slice();
    mapChosen = true;
  }
  paintMap(s);
  const watching = s.source === "watch";
  $("main").classList.toggle("watching", watching);
  $("#activity").hidden = $("#mapBoard").hidden = !watching;
  $("#retryWatch").hidden = !watching || !s.panelError;
  $("#watch").hidden = s.source === "physical";
  text($("#watch span"), watching ? "Stop watching" : "Watch board");
  label($("#watch"), watching ? "Stop watching" : "Watch board");
  if (!watching) return;
  if (!$("#diagnostics").hidden) closeTools();
  const jack = $("#testRoute option[value=jack]");
  jack.disabled = jack.hidden = !s.piJack;
  if (!s.piJack) $("#testRoute").value = "browser";
  $("#port").classList.toggle("down", !s.usbOpen);
  text($("#port span"), (s.usbOpen ? "USB open · " : "") + (s.port || "Uno"));
  text($("#signal"), s.panelError ? "Offline" : s.connected ? "Receiving" :
    s.watchSeconds >= 10 ? "No signal" : "Listening…");
  text($("#coverage"), s.positions.filter(Boolean).length + " / 12 selectors");
  text($("#lampCoverage"), s.lampCoverage + (s.udLive ? " / 8 lamp commands" : " / 8 lamps reported"));
  text($("#stats"), s.bytesRead + " bytes · " + s.records + " SW · " + s.badLines + " rejected" +
    (s.lastLoop === null ? "" : " · Loop " + s.lastLoop));
  const mapped = layout.some((n, i) => n !== s.channelOrder[i]);
  const idle = !s.bytesRead ? "USB open. Move a switch. Still waiting for the first byte." :
    "No recent switch or lamp reports. Listening at 115200 baud.";
  text($("#watchNote"), s.panelError || (!s.connected ? idle :
    (s.udLive && !s.scanning ? "UD1 · Scan disabled." : mapped ? "Custom switch layout." : "Panel layout.") +
    " Paired hours share a contact reading. ? means unknown."));
  const recent = s.recent.slice(0, 3).map(e =>
    `R${pad(layout.indexOf(e.channel)+1)}  SW${e.channel}  ${shortPosition(e.before)} → ${shortPosition(e.after)}`);
  const list = $("#changes");
  text($("#lastMoved"), recent.length ? "Last change  ·  " + recent[0] : "No changes yet");
  if (list.dataset.changes !== String(s.changes)) {
    list.dataset.changes = s.changes;
    list.replaceChildren(...(recent.length ? recent : ["No changes yet"]).map(line => {
      const item = document.createElement("li");
      item.textContent = line;
      return item;
    }));
  }
}
function shortPosition(value) {
  return value === "Left or Right" ? "Open" : value || "—";
}
function paintChannel(node, knob, s, i) {
  const n = layout[i], pos = s.positions[n - 1], changed = pos && s.rotaries[n - 1].changed;
  const hour = s.rotaries[n - 1].clockPosition;
  const degrees = { "12": 0, "9": -90, "6": 180, "3": 90, "3 / 9": 90 }[hour];
  const caption = "SW" + n;
  text(node.querySelector("small"), caption);
  text(node.querySelector("b"), hour || shortPosition(pos));
  node.querySelector(".tag").disabled = true;
  node.classList.toggle("target", !!changed);
  node.classList.toggle("paired", !!hour?.includes("/"));
  node.classList.toggle("unknown", degrees === undefined);
  node.classList.toggle("invalid", pos === "Invalid");
  $("#assignments").children[i].classList.toggle("changed", !!changed);
  knob.querySelector(".scale").replaceChildren();
  knob.style.setProperty("--angle", (degrees ?? 0) + "deg");
  knob.setAttribute("aria-disabled", "true");
  const reading = hour ? hour + " o’clock · raw " + pos : pos || "No report";
  knob.setAttribute("aria-valuetext", reading);
  knob.setAttribute("aria-valuenow", ((degrees ?? 0) + 360) % 360 / 2.7);
  label(knob, node.id + " · " + caption + " · " + reading);
}
