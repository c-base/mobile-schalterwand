"use strict";
const views = ["Signals", "Selectors", "Lamps", "Instruments", "Stereo"];
let view, focusID, viewKey;
function options(items) {
  return Object.entries(items)
    .map(([v, label]) => `<option value="${v}">${label}</option>`)
    .join("");
}
function setupTools() {
  $("#monitor").onclick = () => ($("#diagnostics").hidden ? openTools("Signals") : closeTools());
  $("#diagnostics [data-close]").onclick = closeTools;
  $("#link").onclick = () =>
    current.source === "physical" ? command("source", "physical") : command("link");
  $("#mode").onchange = (e) => command("mode", e.target.value === "3");
  $("#source").onchange = (e) => {
    if (
      e.target.value === "physical" &&
      !confirm(
        "Open the commissioned Uno for receive-only input? This may reset it. Proceed only with a secured, isolated low-voltage panel.",
      )
    ) {
      e.target.value = "virtual";
      return;
    }
    command("source", e.target.value);
  };
  views.forEach((name) => {
    const button = document.createElement("button");
    button.textContent = name;
    button.onclick = () => openTools(name);
    $(".tabs").append(button);
  });
  $("#inspector").onchange = (e) => {
    const field = e.target.dataset.field,
      id = e.target.closest("[data-device]")?.dataset.device;
    if (!field || !id || e.target.type === "range") return;
    const value = e.target.value;
    if (field === "role") command("bind", id, value);
    if (field === "detents") command("detents", id, +value);
    if (field === "mode") command("lamp", id, { mode: value });
    if (field === "source") command("meter", id, { source: value });
  };
  $("#inspector").oninput = (e) => {
    if (e.target.type !== "range") return;
    const id = e.target.closest("[data-device]").dataset.device,
      v = +e.target.value;
    if (id.startsWith("R")) queueMove("rotate", id, v / 100);
    if (id.startsWith("L")) queueMove("lamp", id, { brightness: v });
    if (id.startsWith("M")) queueMove("meter", id, { manual: v, source: "manual" });
  };
}
function closeTools() {
  $("#diagnostics").hidden = true;
  $("#monitor").setAttribute("aria-expanded", "false");
  $("#monitor").focus({ preventScroll: true });
  window.scrollTo(0, 0);
}
function openTools(name, id) {
  view = name;
  focusID = id;
  viewKey = null;
  $("#diagnostics").hidden = false;
  $("#monitor").setAttribute("aria-expanded", "true");
  for (const tab of document.querySelectorAll(".tabs button"))
    tab.setAttribute("aria-pressed", tab.textContent === view);
  if (current) drawTools(current);
  const selected = $("#diagnostics .selected");
  if (innerWidth >= 1100) {
    $("#inspector").scrollTop = 0;
    if (selected) selected.scrollIntoView({ block: "nearest" });
  } else {
    $("#diagnostics").scrollIntoView({ block: "nearest" });
    if (selected) selected.scrollIntoView({ block: "nearest" });
  }
}
const descriptions = {
  Selectors:
    "Assign a role to swap it with its current selector and reset the mission. Detents and continuous travel map to the nearest supported Uno contact.",
  Lamps:
    "Choose Auto for mission control. Brightness applies to each lamp independently. These settings only change the simulation.",
  Instruments:
    "The four physical windows are unwired. Choose an optional virtual gauge or move a slider to set a test value.",
  Stereo: "Test a channel at the current master volume. The speaker grilles on the panel do the same thing.",
};
function renderView(s) {
  if (view === "Signals")
    return `<div class="signals">
    <article><h3>Serial frame · 115200 baud</h3><pre id="wire"></pre></article>
    <article><h3>Panel events</h3><pre id="events"></pre></article>
    <article><h3>ERIKA · recent transmissions</h3><div id="log"></div></article></div>`;
  const intro = `<p>${descriptions[view]}</p>`;
  if (view === "Stereo")
    return (
      intro +
      `<div class="channels">${s.speakers
        .map(
          (id, i) => `<article>
    <button data-test="${id}">${id} · Test ${i ? "right" : "left"}</button><meter min="0" max="1" value="0" aria-label="${id} level"></meter></article>`,
        )
        .join("")}</div>`
    );
  const controls = { Selectors: s.rotaries, Lamps: s.lamps, Instruments: s.meters }[view];
  const roles = Object.fromEntries(
    Object.entries(roleNames).filter(([role]) => !s.reduced || !["verify", "thermal_trim"].includes(role)),
  );
  const stops = Object.fromEntries(
    [0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12].map((i) => [i, i ? i + " stops" : "Continuous"]),
  );
  const select = (id, field, list) =>
    `<select aria-label="${id} ${field}" data-field="${field}">${options(list)}</select>`;
  return (
    intro +
    '<div class="devices">' +
    controls
      .map((c, i) => {
        const fields =
          view === "Selectors"
            ? select(c.id, "role", roles) + select(c.id, "detents", stops)
            : view === "Lamps"
              ? `<span>${lampNames[i]}</span>` +
                select(c.id, "mode", { auto: "Auto", on: "On", off: "Off", blink: "Blink" })
              : select(c.id, "source", { ...meterNames, off: "Unwired" });
        const range = view === "Lamps" ? "brightness" : view === "Selectors" ? "rotation" : "test value";
        return `<article data-device="${c.id}" class="${focusID === c.id ? "selected" : ""}"><strong>${c.id}</strong>${fields}
      <input type="range" min="0" max="100" step="1" aria-label="${c.id} ${range}"><output></output></article>`;
      })
      .join("") +
    "</div>"
  );
}
function drawTools(s) {
  const live = s.source === "physical";
  $("#source").value = s.source;
  $("#source option[value=physical]").disabled = !s.liveAllowed;
  $("#mode").value = s.reduced ? "3" : "5";
  $("#mode").disabled = live;
  $("#link").disabled = live && !s.panelError;
  text(
    $("#link"),
    live ? (s.panelError ? "Retry" : "Physical input") : s.connected ? "Disconnect" : "Reconnect",
  );
  text(
    $("#ioNote"),
    s.panelError ||
      (live
        ? "Read-only input from a commissioned panel. All outputs are virtual."
        : s.liveAllowed
          ? "Switching input or mission restarts the simulation."
          : "Virtual I/O only. For live input, launch with a commissioned Uno and the panel flags."),
  );
  const key = [view, s.reduced, s.source].join();
  if (viewKey !== key) {
    $("#inspector").innerHTML = renderView(s);
    for (const b of document.querySelectorAll("[data-test]")) b.onclick = () => testSpeaker(b.dataset.test);
    viewKey = key;
  }
  if (view === "Signals") {
    text($("#wire"), s.frame.trim() || "NO SIGNAL");
    text(
      $("#events"),
      s.history
        .slice()
        .reverse()
        .map((e) => e.id + "   " + e.text)
        .join("\n") || "Waiting for input",
    );
    text($("#log"), s.transcript.slice().reverse().join("\n\n"));
  } else if (view === "Stereo") {
    const levels = audio.levels();
    document.querySelectorAll(".channels meter").forEach((meter, i) => (meter.value = levels[i]));
  } else {
    const controls = { Selectors: s.rotaries, Lamps: s.lamps, Instruments: s.meters }[view];
    document.querySelectorAll("[data-device]").forEach((row, i) => {
      const c = controls[i],
        rot = view === "Selectors",
        lamp = view === "Lamps";
      const val = Math.round(rot ? c.value * 100 : lamp ? c.brightness : c.value);
      row.querySelectorAll("select").forEach((el) => {
        const value = String(c[el.dataset.field]);
        if (el.value !== value) el.value = value;
        el.disabled = rot && live;
      });
      const range = row.querySelector("input");
      if (!range.matches(":active")) range.value = val;
      range.disabled = rot && (live || s.paused);
      text(
        row.querySelector("output"),
        rot ? positionText(c, s.positions[i]) + " · " + val + "%" : val + "%",
      );
    });
  }
}
