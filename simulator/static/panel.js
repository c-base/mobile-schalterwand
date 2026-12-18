"use strict";
const $ = selector => document.querySelector(selector);
const audio = new BoardAudio();
const names = ["Start", "Reserve bus", "Drive isolate", "Thermal trim", "Verify"];
const lights = ["Start", "Reserve", "Isolation", "Thermal", "Verify", "Stable", "Fault", "Link"];
const phaseNames = {IDLE:"Standby", ORIENTATION:"Briefing", TRANSFER:"Power transfer",
  ISOLATE:"Drive isolation", REGULATE:"Thermal control", VERIFY:"Verification",
  CHECK:"Stability check", WIN:"Crew safe", FAIL:"Containment lost", RESET:"Reset required",
  OFFLINE:"Disconnected"};
let current, soundOn = false;

function dial(container, title, low, high, inverse) {
  // 100-degree moving-coil meter, drawn in its own local coordinate system.
  const angle = n => n - 50;
  const point = (n, r) => {
    const a = angle(n) * Math.PI / 180;
    return [120 + Math.sin(a) * r, 139 - Math.cos(a) * r];
  };
  const arc = (a,b,r) => `M${point(a,r)} A${r} ${r} 0 0 1 ${point(b,r)}`;
  let ticks = "";
  for (let n=0; n<=100; n+=2) {
    const major = n%10===0, [x, y] = point(n, 87);
    ticks += `<path d="M${point(n,109)} L${point(n,major ? 98 : 104)}" stroke-width="${major ? 1.8 : 1}" stroke="#292820"/>`;
    if (n%20===0) ticks += `<text x="${x}" y="${y+4}" font-size="12">${n}</text>`;
  }
  container.innerHTML = `<svg viewBox="0 0 240 146" role="img" aria-label="${title}" preserveAspectRatio="none">
    <g fill="#282924" text-anchor="middle" font-family="Arial Narrow, sans-serif" font-weight="bold">
      <g fill="none">
        <path stroke-width="1.3" stroke="#282924" d="${arc(0,100,109)}"/>
        <path stroke-width="5.5" stroke="#b53c20" d="${arc(inverse ? high : 0,inverse ? 100 : low,114)}"/>
        <path stroke-width="5.5" stroke="#467761" d="${arc(inverse ? 0 : high,inverse ? low : 100,114)}"/>
      </g>
      ${ticks}
      <text x="120" y="12" font-size="8" letter-spacing="2">KSS  •  21</text>
      <text x="120" y="94" font-size="16" letter-spacing="1.6">${title}</text>
      <path d="M12 128H70M170 128H228" stroke="#554e41" opacity=".4"/>
      <text x="31" y="119" font-size="9" letter-spacing="1.2">0–100</text>
      <text x="210" y="120" font-size="14">%</text>
    </g>
    <g class="needle">
      <path d="M119 139L121 23L124 139Z" fill="#40372e" opacity=".3" transform="translate(2 2)"/>
      <path d="M117.8 139L119.5 22H120.5L122.2 139Z" fill="#b2371d" stroke="#6b2214" stroke-width=".4"/>
    </g>
    <path d="M77 146 L80 120 Q120 97 160 120 L163 146Z" fill="#252828" stroke="#121513"/>
    <text class="value" fill="#f3ecd4" x="120" y="136" text-anchor="middle" font-family="Consolas, monospace" font-weight="bold" font-size="18"></text>
  </svg>`;
}
dial($("#power"), "BUS POWER", 45, 65, false);
dial($("#strain"), "CORE STRAIN", 35, 85, true);
for (const x of ["1.04cqw","calc(100% - 2.22cqw)"]) {
  for (const [i,y] of [1.05, 35, null].entries()) {
    const screw = document.createElement("i");
    screw.className = "screw";
    screw.style.left = x;
    screw.style[y ? "top" : "bottom"] = (y || 1.05) + "cqw";
    screw.style.transform = "rotate(" + (i*37 + (x.includes("calc") ? 62 : 0)) + "deg)";
    $(".face").append(screw);
  }
}
$("#bar").innerHTML = "<i></i>".repeat(20);
$(".lamps").innerHTML = lights.map(name=>`<div class="lamp off">${name.toUpperCase()}</div>`).join("");

function switches(reduced) {
  $(".bank").innerHTML = Array.from({length:12}, (_,index) => {
    const n = index+1, num = String(n).padStart(2,"0"), spare = n > (reduced ? 3 : 5);
    const title = spare ? "Spare" : names[index];
    const labels = spare ? ["DN","L/R","UP"] : n===4 ? ["LOW","BAND","HIGH"] : ["OFF","ON"];
    const positions = labels.length===2 ? ["Down","Up"] : ["Down","Left or Right","Up"];
    const options = positions.map((raw,i) => `<button class="detent ${i===0?"first":i===positions.length-1?"last":"middle"}" data-pos="${raw}" aria-label="SW${n} ${title} ${labels[i]}">${labels[i]}</button>`).join("");
    return `<div class="control ${spare?"spare":""}" data-id="${n}">
      <div class="dial">${options}
        <button class="rotary" aria-label="SW${n} ${title}"><span class="grip"></span></button>
      </div>
      <button class="tag" aria-label="Cycle SW${n} ${title}"><small>SW${num}</small>${title.toUpperCase()}</button>
    </div>`;
  }).join("");
}
$(".bank").addEventListener("click", e=>{
  const button = e.target.closest("button");
  if (button && !current?.paused) command("switch", Number(button.closest(".control").dataset.id), button.dataset.pos);
});
function text(el, value) {
  if (el.textContent !== value) el.textContent = value;
}
function icon(button, name, label) {
  $(button+" use").setAttribute("href","#"+name);
  text($(button+" span"),label);
}
function draw(s) {
  if (!current || current.reduced!==s.reduced) switches(s.reduced);
  const old = current;
  current = s;
  for (const id of ["strain","power"]) {
    if (old && s[id]===old[id] && s.connected===old.connected) continue;
    const value = s.connected ? s[id] : 0;
    $("#"+id+" .needle").style.transform = `rotate(${value-50}deg)`;
    text($("#"+id+" .value"), s.connected ? String(Math.round(value)).padStart(3,"0") : "---");
  }
  const time = [Math.floor(s.remaining/60),s.remaining%60].map(n=>String(n).padStart(2,"0")).join(":");
  text($("#clock"),s.connected ? time : "--:--");
  text($("#phase"), s.paused ? "PAUSED" : phaseNames[s.phase].toUpperCase());
  text($("#countdown"),s.connected && !s.paused && s.countdown ? s.countdown+" s" : "");
  text($("#capacity"),s.connected ? Math.round(s.capacity)+"%" : "—");
  $("#bar").querySelectorAll("i").forEach((el,i)=>el.classList.toggle("lit",s.connected && s.capacity>i*5));
  text($("#message"),s.message);
  $(".phase").classList.toggle("warning",!s.connected || s.phase==="FAIL");
  if (s.paused !== old?.paused) icon("#pauseButton",s.paused?"play":"pause",s.paused?"Resume":"Pause");
  $("#pauseButton").disabled = !s.connected;
  const lightsOn = [
    s.positions[0]==="Up", s.reserve, s.isolated, s.trim===60,
    ["CHECK","WIN"].includes(s.phase), ["VERIFY","CHECK","WIN"].includes(s.phase),
    s.phase==="FAIL" || (s.strain>=90 && s.phase!=="WIN"), true
  ];
  document.querySelectorAll(".lamp").forEach((el,i)=>{
    const style = !s.connected ? (i===6 ? "red" : "off") : s.active===i+1 ? "amber pulse" :
      lightsOn[i] ? (i===6 ? "red":"green") : i===3 && s.trim>75 ? "red" : "off";
    if (el.className!=="lamp "+style) el.className="lamp "+style;
    el.setAttribute("aria-label",lights[i]+" "+style);
  });
  document.querySelectorAll(".control").forEach((el,i)=>{
    const pos = s.positions[i];
    el.classList.toggle("target",s.active===i+1);
    el.querySelector(".rotary").style.setProperty("--angle",({Down:-52,Up:52,"Left or Right":0})[pos]+"deg");
    el.querySelectorAll("button").forEach(b=>b.disabled=s.paused);
    el.querySelectorAll(".detent").forEach(b=>b.setAttribute("aria-pressed",b.dataset.pos===pos));
    el.title = "SW"+(i+1)+" · "+pos+(el.classList.contains("spare")?" · I/O only":"");
  });
  document.querySelectorAll("[data-speed]").forEach(b=>b.setAttribute("aria-pressed",Number(b.dataset.speed)===s.speed));
  text($("#port span"),s.connected ? "Virtual Uno" : "Disconnected");
  $("#port").classList.toggle("down",!s.connected);
  text($("#link"),s.connected ? "Disconnect" : "Reconnect");
  text($("#wire"),s.frame.trim() || "NO SIGNAL");
  $("#mode").value=s.reduced?"3":"5";
  if (!old || old.transcript.join()!==s.transcript.join()) {
    $("#log").replaceChildren(...s.transcript.slice().reverse().map(line=>{
      const p=document.createElement("p"); p.textContent=line; return p;
    }));
  }
  audio.update(s);
}

// Serialize clicks and ticks so a slow request can't roll back switch state.
let pending=Promise.resolve(), polling=false;
function command(action,value,position) {
  pending = pending.then(async()=>{
    const r = await fetch("/board",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({action,value,position})});
    if (r.ok) draw(await r.json());
    else if (r.status!==400) throw Error("No board response");
  }).catch(()=>{
    if (soundOn) stopAudio();
    text($("#phase"),"SERVER OFFLINE");
    text($("#message"),"Restart Board Simulator to reconnect.");
    $("#port").classList.add("down");
    text($("#port span"),"Offline");
  });
  return pending;
}
function stopAudio() {
  audio.disable(); soundOn=false; icon("#sound","muted","Sound off");
  $("#sound").setAttribute("aria-pressed","false");
}
$("#sound").onclick=async()=>{
  if (soundOn) return stopAudio();
  try {
    await audio.enable(); soundOn=true; icon("#sound","volume","Sound on");
    $("#sound").setAttribute("aria-pressed","true");
  } catch { stopAudio(); icon("#sound","muted","No audio"); }
};
$("#pauseButton").onclick=()=>command("pause");
$("#resetButton").onclick=()=>command("reset");
$("#link").onclick=()=>command("link");
$("#mode").onchange=e=>command("mode",e.target.value==="3");
document.querySelectorAll("[data-speed]").forEach(b=>b.onclick=()=>command("speed",Number(b.dataset.speed)));
$("#monitor").onclick=()=>{
  const d=$("#diagnostics");
  if(d.open) return d.close();
  d.show();
  $("#monitor").setAttribute("aria-expanded","true");
  if (innerWidth<1120) d.scrollIntoView({block:"start"});
};
$("#diagnostics").onclose=()=>$("#monitor").setAttribute("aria-expanded","false");
$("#help").onclick=()=>$("#manual").showModal();
document.querySelectorAll("[data-close]").forEach(b=>b.onclick=()=>b.closest("dialog").close());
document.addEventListener("keydown",e=>{
  if(e.key==="Escape" && !$("#manual").open) $("#diagnostics").close();
  if(e.ctrlKey || e.metaKey || e.altKey || e.repeat || $("#manual").open || e.target.matches("select")) return;
  const key=e.key.toLowerCase(), n=({s:1,r:2,i:3,v:5})[key];
  if(key==="m") $("#sound").click();
  if(key==="p") $("#pauseButton").click();
  if(key==="?") $("#help").click();
  if(!current || current.paused) return;
  if(n && !(n===5 && current.reduced)) command("switch",n);
  if(["1","2","3"].includes(key) && !current.reduced) command("switch",4,["Down","Left or Right","Up"][+key-1]);
});
command("poll");
setInterval(async()=>{
  if(!polling) {
    polling=true;
    await command("poll");
    polling=false;
  }
}, 120);
