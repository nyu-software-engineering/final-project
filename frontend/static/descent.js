const settings = {
  feedbackMs: 1500,
  categories: [
    { points: 0, name: "404 Not Found", color: "#ff838e" },
    { points: 10, name: "Hello World", color: "#82ffad" },
    { points: 15, name: "Hack", color: "#52edff" },
    { points: 30, name: "Standard Input", color: "#8dafff" },
    { points: 60, name: "Rare Byte", color: "#cf99ff", stars: 1 },
    { points: 85, name: "Deep Debug", color: "#ff90d6", stars: 2 },
    { points: 100, name: "Root Access Granted", color: "#ffda68", stars: 3, gold: true }
  ],
  metersPerPoint: 10,
  maxSpeed: 300, // Average meters per second at full points.
  maxDepth: 7000,
  questions: 7,
  previewMaxPoints: 100,
  fadeMeters: 200,
  layers: [
    { name: "Hardware", start: 0 },
    { name: "Memory", start: 1000, opacity: "--memory" },
    { name: "Network", start: 3000, opacity: "--network" },
    { name: "Computer Core", start: 5000, opacity: "--core" }
  ]
};
const scene = document.querySelector("main");
const counter = scene.querySelector(".depth strong");
const preview = scene.querySelector("#preview");
const trail = scene.querySelector(".trail");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const points = scene.querySelector("#points");
const layer = scene.querySelector("#layer");
const level = scene.querySelector("#level");
let depth = Number(counter.textContent);
let moving = false;
const award = scene.querySelector("#award");
let showingAward = false;

const turns = scene.querySelector("#turns");
let completed = 0;
if (points) points.max = settings.previewMaxPoints;

const pixelsPerMeter = 1.2;
const readingMs = 2200;
const landmarks = scene.querySelector(".landmarks");
const markers = [
  [256, "8-Bit Limit"],
  [404, "Page Not Found"],
  [512, "Binary Checkpoint"],
  [1024, "One Kibibyte"],
  [2048, "Memory Expansion"],
  [3141, "Pi Checkpoint"],
  [4096, "Memory Page"],
  [6144, "Approaching the Core"]
].filter(([at]) => at < settings.maxDepth);

for (const [at, label] of [...markers, [settings.maxDepth, "System Fully Explored"]]) {
  const sign = document.createElement("div");
  sign.className = at === settings.maxDepth ? "floor" : "sign";
  sign.style.setProperty("--at", at);
  sign.textContent = at.toLocaleString("en-US") + " m\n" + label;
  landmarks.append(sign);
}

function gameOver() {
  return completed >= settings.questions || depth >= settings.maxDepth;
}

function updatePreview() {
  turns.textContent = completed + "/" + settings.questions;
  if (!preview) return;
  const done = gameOver();
  preview.disabled = moving || showingAward || done;
  points.disabled = moving || showingAward || done;
  preview.textContent = done ? "Complete" : "Test descent";
}

function renderDepth() {
  const { layers, fadeMeters } = settings;
  let active = 0;
  for (let i = 1; i < layers.length; i++) {
    const { start, opacity } = layers[i];
    const width = Math.min(fadeMeters, start - layers[i - 1].start);
    const t = Math.max(0, Math.min(1, 1 + (depth - start) / width));
    scene.style.setProperty(opacity, t * t * (3 - 2 * t));
    if (depth >= start) active = i;
  }
  scene.style.setProperty("--travel", depth * pixelsPerMeter + "px");
  landmarks.style.setProperty("--depth", depth);
  landmarks.classList.toggle("arrived", depth >= settings.maxDepth);
  counter.textContent = String(Math.floor(depth));
  layer.textContent = layers[active].name;
  level.textContent = "Layer 0" + (active + 1);
}

updatePreview();
renderDepth();

function emitPixel(gold = false) {
  const pixel = document.createElement("i");
  if (gold) pixel.className = "gold";
  pixel.style.left = (Math.random() - 0.5) * 24 + "px";
  pixel.style.setProperty("--spread", (Math.random() - 0.5) * 50 + "px");
  pixel.addEventListener("animationend", () => pixel.remove(), { once: true });
  trail.append(pixel);
}

// One continuous ease-in and ease-out, independent of the signs passed.
function depthAt(elapsed, start, end, duration, crossed) {
  if (reducedMotion.matches) {
    return crossed[Math.floor(elapsed / readingMs)] ?? end;
  }
  const t = Math.min(1, elapsed / duration);
  return start + (end - start) * t * t * (3 - 2 * t);
}

function travelDuration(meters, earned) {
  const fraction = Math.min(1, earned / settings.previewMaxPoints);
  // Weight the extra speed toward higher awards.
  const speed = settings.maxSpeed * Math.sqrt(fraction) * (0.7 + 0.3 * fraction);
  return Math.max(600, meters * 1000 / speed);
}

// Accept a relative distance in whole meters from the preview or future game.
function descend(meters, earned = meters / settings.metersPerPoint) {
  if (moving || showingAward || gameOver() || !Number.isSafeInteger(meters) || meters <= 0) return false;
  completed++;
  animateDescent(meters, earned);
  return true;
}

function animateDescent(meters, earned, onFinish) {
  meters = Math.min(meters, settings.maxDepth - depth);
  moving = true;
  updatePreview();
  const end = depth + meters;
  let start, crossed, duration, reduced;
  const gold = settings.categories.some(item => item.gold && item.points === earned);
  // The scene lasts for one game. Only the particle bonus is per turn.
  if (gold) scene.classList.add("root-glow");
  let started;
  let lastPixel = -Infinity;

  function frame(now) {
    // Changing motion mode starts a new segment at the last rendered depth.
    if (reduced !== reducedMotion.matches) {
      reduced = reducedMotion.matches;
      started = now;
      start = depth;
      crossed = markers.map(([at]) => at).filter(at => start < at && at <= end);
      duration = travelDuration(end - start, earned);
      if (reduced) trail.replaceChildren();
    }
    const elapsed = now - started;
    depth = depthAt(elapsed, start, end, duration, crossed);
    renderDepth();

    if (depth < end) {
      if (!reducedMotion.matches && now - lastPixel >= 45) {
        emitPixel(gold);
        if (gold) emitPixel(true);
        lastPixel = now;
      }
      requestAnimationFrame(frame);
    } else {
      moving = false;
      updatePreview();
      onFinish?.();
    }
  }

  requestAnimationFrame(frame);
}

// Pass the points earned on this turn, not the cumulative score.
function descendForPoints(earned) {
  if (!Number.isSafeInteger(earned) || earned <= 0) return false;
  return descend(Math.round(earned * settings.metersPerPoint), earned);
}

// Present an already-earned award. The preview also accepts custom distances.
function showAward(earned, onFinish) {
  if (moving || showingAward || gameOver() || !Number.isSafeInteger(earned) || earned < 0) return false;
  completed++;
  const category = settings.categories.find(item => item.points === earned);
  const stars = category?.stars ?? 0;
  const label = category ? category.name + "\n" : "";
  showingAward = true;
  award.style.color = category?.color ?? "#e0ffed";
  award.style.setProperty("--glow", stars * 5 + "px");
  award.dataset.stars = "✦".repeat(stars);
  award.textContent = label + (earned ? "+" : "") + earned + (earned === 1 ? " point" : " points");
  updatePreview();

  setTimeout(() => {
    award.textContent = "";
    showingAward = false;
    if (earned) animateDescent(Math.round(earned * settings.metersPerPoint), earned, onFinish);
    else {
      updatePreview();
      onFinish?.();
    }
  }, settings.feedbackMs);
  return true;
}

preview?.addEventListener("click", () => {
  if (preview.disabled || !points.reportValidity()) return;
  showAward(points.valueAsNumber);
});

// On reload, paint the saved position without replaying settled turns.
function restoreDescent(state) {
  completed = state.completed_turns;
  depth = state.total_score * settings.metersPerPoint;
  if (state.turns.some(turn => settings.categories.some(c => c.gold && c.points === turn.points))) {
    scene.classList.add("root-glow");
  }
  renderDepth();
  updatePreview();
}
