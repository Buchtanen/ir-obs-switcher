import { openOverlaySocket } from "./overlay-socket.js?v=1.2.23";
import { Broadcast, sysinfoMode } from "./broadcast-model.js?v=1.2.23";

const params = new URLSearchParams(location.search);
const onlyTech = params.get("view") === "sysinfo";
const model = new Broadcast();
const byId = id => document.getElementById(id);
const stage = byId("broadcast");
const tech = byId("tech");
const notice = byId("notice");
let expiry;
let watchdog;
let raceWatchdog;

function fit() {
  const scale = Math.min(innerWidth / 1920, innerHeight / 1080);
  stage.style.transform = "scale(" + scale + ")";
}

function text(node, value) {
  const next = String(value ?? "");
  if (node.textContent !== next) node.textContent = next;
}

function row(node, cells) {
  node.hidden = !cells;
  if (!cells) return;
  for (let i = 0; i < cells.length; i++) text(node.children[i], cells[i]);
}

function drawRace() {
  const frame = model.frame(performance.now());
  byId("race").hidden = !frame || onlyTech;
  clearTimeout(expiry);
  if (!frame || onlyTech) return;
  const r = model.race;
  text(byId("class"), r.class_name || frame.phase);
  text(byId("track"), r.track_name);
  byId("track").hidden = !r.track_name;
  text(byId("phase"), frame.phase);
  byId("phase").hidden = !r.class_name;
  row(byId("lap"), frame.lap && [model.config.copyCatalog?.["broadcast.lap"], frame.lap]);
  text(byId("battle"), frame.title);
  byId("battle").hidden = !frame.title;
  text(byId("context"), frame.context);
  byId("context").hidden = !frame.context;
  byId("player").classList.toggle("wide", frame.player[0].length > 3);
  row(byId("player"), frame.player);
  row(byId("ahead"), frame.ahead);
  row(byId("behind"), frame.behind);
  const flash = frame.notice;
  row(notice, flash && [flash.title, flash.value, flash.detail]);
  if (flash) {
    if (notice.dataset.until !== String(flash.until)) {
      notice.dataset.until = String(flash.until);
      if (!matchMedia("(prefers-reduced-motion: reduce)").matches && notice.animate) {
        notice.animate([{ opacity: 0, transform: "translateX(26px)" }, { opacity: 1, transform: "none" }], 180);
      }
    }
    notice.dataset.tone = flash.tone || "white";
    notice.children[1].hidden = !flash.value;
    expiry = setTimeout(drawRace, Math.max(1, Math.ceil(flash.until - performance.now())));
  }
}

function unit(n, suffix = "", decimals = 0) {
  return Number.isFinite(n) && n >= 0 ? n.toFixed(decimals) + suffix : "";
}

function capacity(used, total) {
  return unit(used, "", 1) && unit(total) ? unit(used, "", 1) + "/" + unit(total, " GB") : "";
}

function drawTech() {
  const mode = sysinfoMode(params, model.config.sysinfo);
  const { performance: perf = {}, cpu = {}, gpu = {}, memory = {} } = model.system;
  const pulse = model.bio.connected ? unit(model.bio.bpm) : "";
  const readings = [
    ["FPS", unit(perf.fps)], ["FRAME", unit(perf.frametime, " ms", 1)],
    ["CPU", unit(cpu.load, "%")], ["GPU", unit(gpu.load, "%")],
  ];
  if (mode === "full") readings.push(
    ["CPU", unit(cpu.frequency, " GHz", 2)], ["CPU", unit(cpu.temperature, "°C")],
    ["CPU", unit(cpu.power, " W")], ["GPU", unit(gpu.temperature, "°C")],
    ["GPU", unit(gpu.power, " W")], ["GPU", unit(gpu.clock, " MHz")],
    ["VRAM", capacity(gpu.vram_used, gpu.vram_total)], ["RAM", capacity(memory.used, memory.total)],
  );
  readings.push(["BPM", pulse]);
  const visible = mode === "off" ? [] : readings.filter(([, value]) => value);
  tech.hidden = !visible.length;
  stage.classList.toggle("full", mode === "full" && !tech.hidden);
  stage.classList.toggle("compact", mode === "compact" && !tech.hidden);
  tech.dataset.mode = mode;
  while (tech.children.length > visible.length) tech.lastElementChild.remove();
  for (const [i, [label, value]] of visible.entries()) {
    let cell = tech.children[i];
    if (!cell) {
      cell = document.createElement("div");
      cell.append(document.createElement("small"), document.createElement("strong"));
      tech.append(cell);
    }
    cell.classList.toggle("pulse", label === "BPM");
    row(cell, [label, value]);
  }
}

function clear() {
  clearTimeout(watchdog);
  clearTimeout(raceWatchdog);
  model.clearFeed();
  drawRace();
  drawTech();
}

function receive(message) {
  model.receive(message, performance.now());
  if (message.type === "snapshot" || message.type === "state") {
    clearTimeout(watchdog);
    watchdog = setTimeout(clear, 8000);
    if (message.type === "snapshot" || message.domain === "race") {
      clearTimeout(raceWatchdog);
      if (model.race.connected) raceWatchdog = setTimeout(() => {
        model.receive({type: "state", domain: "race", data: {}}, performance.now());
        drawRace();
      }, 3000);
    }
    if (message.type === "snapshot") document.documentElement.lang = model.config.language || "en";
    if (message.domain !== "race") drawTech();
  }
  if (message.domain !== "bio" && message.domain !== "system") drawRace();
}

fit();
window.addEventListener("resize", fit);
openOverlaySocket(receive, clear);
