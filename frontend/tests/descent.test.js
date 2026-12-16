const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");

function setup() {
  const counter = { textContent: "0" };
  const motion = { matches: false };
  let click, frame, pixel = null;
  const styles = {};
  const award = { dataset: {}, style: { setProperty() {} } };
  let timeout;
  const layer = {};
  const turns = {};
  const points = { valueAsNumber: 10, reportValidity: () => true };
  const button = {
    addEventListener: (_, handler) => { click = handler; }
  };
  const particles = [];
  const trail = {
    append: item => { particles.push(item); pixel = item; },
    replaceChildren: () => { pixel = null; }
  };
  const signs = [];
  const landmarks = {
    style: { setProperty(key, value) { styles[key] = value; } },
    append: sign => signs.push(sign),
    classList: { toggle: (_, arrived) => { landmarks.arrived = arrived; } }
  };
  const scene = {
    classList: { add(key) { styles[key] = true; } },
    querySelector: key => ({
      "#award": award, ".landmarks": landmarks, ".depth strong": counter, "#preview": button, ".trail": trail,
      "#points": points, "#layer": layer, "#level": {}, "#turns": turns
    })[key],
    style: { setProperty: (key, value) => { styles[key] = value; } }
  };
  const context = {
    document: {
      querySelector: () => scene,
      createElement: () => ({
        style: { setProperty(key, value) { this[key] = value; } },
        addEventListener(_, handler) { this.finish = handler; },
        remove() { pixel = null; }
      })
    },
    setTimeout(handler, ms) {
      assert.equal(ms, 1500);
      timeout = handler;
    },
    matchMedia: () => motion,
    requestAnimationFrame: handler => { frame = handler; }
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../static/descent.js"), "utf8"), context, { filename: path.resolve(__dirname, "../static/descent.js") });
  return {
    context, points, counter, styles, layer, turns, motion, button, click, signs, landmarks,
    particles, award, finishAward: () => timeout(), tick: time => frame(time), pixel: () => pixel
  };
}

test("seven full turns accumulate through all four layers", () => {
  const game = setup();
  const { context, points, counter, styles, layer, turns, button, click, tick } = game;
  assert.equal(context.descend(-1), false);
  assert.equal(context.descendForPoints(0), false);
  points.valueAsNumber = 100;
  for (let i = 0; i < 7; i++) {
    click();
    game.finishAward();
    tick(0);
    assert.equal(button.disabled, true);
    assert.equal(context.descend(10), false);
    tick(2500);
    assert.ok(Number(counter.textContent) > i * 1000);
    game.pixel().finish();
    assert.equal(game.pixel(), null);
    tick(12000);
    assert.equal(counter.textContent, String((i + 1) * 1000));
    assert.equal(turns.textContent, (i + 1) + "/7");
    assert.equal(layer.textContent, i < 2 ? "Memory" : i < 4 ? "Network" : "Computer Core");
  }
  assert.equal(game.signs.length, 9);
  assert.equal(game.signs.at(-1).textContent, "7,000 m\nSystem Fully Explored");
  assert.equal(game.landmarks.arrived, true);
  assert.equal(styles["--travel"], "8400px");
  assert.equal(button.disabled, true);
  assert.equal(context.descend(1), false);
});

test("each fade follows depth and oversized awards stop at the cap", () => {
  const { context, styles, motion, tick, counter } = setup();
  motion.matches = true;
  for (const key of ["--memory", "--network", "--core"]) {
    context.descend(key === "--memory" ? 800 : 1800);
    tick(0);
    tick(10000);
    assert.equal(styles[key], 0);
    motion.matches = false;
    context.descendForPoints(20);
    tick(0);
    const duration = context.travelDuration(200, 20);
    tick(duration / 2);
    assert.equal(styles[key], 0.5);
    tick(duration);
    motion.matches = true;
    assert.equal(styles[key], 1);
  }
  context.descendForPoints(500);
  tick(0);
  tick(10000);
  assert.equal(counter.textContent, "7000");
});

test("zero points use one turn and seven mixed awards end below the cap", () => {
  const { motion, points, click, tick, counter, turns, button, finishAward } = setup();
  motion.matches = true;
  for (const award of [0, 10, 20, 30, 40, 50, 60]) {
    points.valueAsNumber = award;
    click();
    finishAward();
    if (award) { tick(0); tick(10000); }
  }
  click();
  assert.equal(turns.textContent, "7/7");
  assert.equal(counter.textContent, "2100");
  assert.equal(button.disabled, true);
});

test("higher awards increase average speed while keeping ten meters per point", () => {
  let previous = 0;
  for (const earned of [1, 10, 15, 30, 60, 85, 100]) {
    const { context, counter, tick } = setup();
    const duration = context.travelDuration(earned * 10, earned);
    const fraction = earned / 100;
    const oldSpeed = 200 * Math.sqrt(fraction) * (0.7 + 0.3 * fraction);
    const oldDuration = Math.max(900, earned * 10000 / oldSpeed);
    assert.ok(Math.abs(duration * 1.5 - oldDuration) < 1e-9);
    const speed = earned * 10000 / duration;
    assert.ok(speed > previous);
    previous = speed;
    context.descendForPoints(earned);
    tick(0);
    tick(duration);
    assert.equal(counter.textContent, String(earned * 10));
  }
});

test("full speed eases once and keeps each sign in the central 54% for at least 1⅓ seconds", () => {
  const { context, tick, styles } = setup();
  const times = new Map([256, 404, 512, 1024, 2048, 3141, 4096, 6144].map(at => [at, 0]));
  const duration = context.travelDuration(1000, 100);
  assert.equal(duration, 10000 / 3);
  const css = fs.readFileSync(path.join(__dirname, "../static/game.css"), "utf8");
  const signSpeed = Number(css.match(/min\(1\.2px, ([0-9.]+)dvh\)/)[1]);
  for (let turn = 0; turn < 7; turn++) {
    context.descendForPoints(100);
    let previous = turn * 1000;
    let speed = 0;
    for (let frame = 0; frame <= 250; frame++) {
      const ms = duration * (frame / 250);
      tick(ms);
      const depth = styles["--depth"];
      const delta = depth - previous;
      assert.ok(ms === 0 || delta > 0);
      assert.ok(ms <= duration / 2 ? delta >= speed : delta <= speed + 1e-9);
      speed = delta;
      previous = depth;
      for (const [at, time] of times) {
        if (Math.abs(depth - at) * signSpeed <= 27) times.set(at, time + duration / 250);
      }
    }
  }
  for (const [at, time] of times) assert.ok(time >= 2000 / 1.5, String(at));
});

test("Root Access stays gold until a new game, with bonus particles only on 100", () => {
  const { context, tick, styles, particles } = setup();
  context.descendForPoints(100);
  for (const ms of [0, 1100, 1700, 3333]) {
    tick(ms);
    assert.equal(styles["root-glow"], true);
  }
  assert.equal(particles.length, 8);
  assert.ok(particles.every(pixel => pixel.className === "gold"));
  tick(5000);
  assert.equal(styles["root-glow"], true);
  context.descendForPoints(85);
  tick(5100);
  assert.equal(styles["root-glow"], true);
  assert.equal(particles.length, 9);
  assert.notEqual(particles.at(-1).className, "gold");
  tick(11000);
  assert.equal(styles["root-glow"], true);
  const next = setup();
  next.context.descendForPoints(10);
  next.tick(0);
  assert.ok(!next.styles["root-glow"]);

});

test("landing on a sign does not replay it on the next turn", () => {
  const { context, tick, counter, button } = setup();
  context.descend(256);
  tick(0);
  tick(4100);
  assert.equal(counter.textContent, "256");
  context.descend(10);
  tick(0);
  tick(900);
  assert.equal(button.disabled, false);
  assert.equal(counter.textContent, "266");
});

test("reduced motion steps through landmarks without particles", () => {
  const { context, motion, tick, counter, pixel } = setup();
  motion.matches = true;
  context.descend(1000);
  [256, 404, 512, 1000].forEach((at, index) => {
    tick(index * 2200);
    assert.equal(counter.textContent, String(at));
    assert.equal(pixel(), null);
  });
});

test("feedback precedes movement and zero leaves depth unchanged", () => {
  const game = setup();
  const { award, points, counter, button, turns, click, finishAward, tick } = game;
  const colors = new Set();
  let depth = 0;
  for (const [value, label, stars] of [
    [10, "Hello World", 0], [0, "404 Not Found", 0], [15, "Hack", 0],
    [30, "Standard Input", 0], [60, "Rare Byte", 1], [85, "Deep Debug", 2],
    [100, "Root Access Granted", 3]
  ]) {
    points.valueAsNumber = value;
    click();
    click();
    assert.equal(award.textContent, label + "\n" + (value ? "+" : "") + value + " points");
    assert.equal(award.dataset.stars.length, stars);
    colors.add(award.style.color);
    assert.equal(button.disabled, true);
    assert.equal(counter.textContent, String(depth));
    assert.equal(game.context.descend(5), false);
    finishAward();
    assert.equal(award.textContent, "");
    if (value) { tick(0); tick(15000); }
    depth += value * 10;
    assert.equal(counter.textContent, String(depth));
  }
  assert.equal(colors.size, 7);
  assert.equal(turns.textContent, "7/7");
});

test("custom test points do not imply a category", () => {
  const { context, award } = setup();
  assert.equal(context.showAward(-1), false);
  assert.equal(context.showAward(1), true);
  assert.equal(award.textContent, "+1 point");
});

test("switching motion preferences resumes from the current depth in both directions", () => {
  const { context, motion, counter, tick, pixel, button } = setup();
  context.descendForPoints(100);
  tick(0);
  tick(1400);
  assert.equal(counter.textContent, "381");
  motion.matches = true;
  tick(1416);
  assert.equal(counter.textContent, "404");
  assert.equal(pixel(), null);
  tick(3616);
  assert.equal(counter.textContent, "512");
  motion.matches = false;
  tick(3632);
  assert.equal(counter.textContent, "512");
  tick(4800);
  assert.ok(Number(counter.textContent) > 512);
  tick(9000);
  assert.equal(counter.textContent, "1000");
  assert.equal(button.disabled, false);
});

test("all nine signs have the correct positions and names", () => {
  const { signs } = setup();
  assert.deepEqual(signs.map(sign => [sign.style["--at"], sign.textContent]), [
    [256, "256 m\n8-Bit Limit"],
    [404, "404 m\nPage Not Found"],
    [512, "512 m\nBinary Checkpoint"],
    [1024, "1,024 m\nOne Kibibyte"],
    [2048, "2,048 m\nMemory Expansion"],
    [3141, "3,141 m\nPi Checkpoint"],
    [4096, "4,096 m\nMemory Page"],
    [6144, "6,144 m\nApproaching the Core"],
    [7000, "7,000 m\nSystem Fully Explored"]
  ]);
});

test("all entry points honor the seven-turn limit even below the depth cap", () => {
  const { context, finishAward, tick, turns, counter, button } = setup();
  for (let i = 0; i < 7; i++) {
    assert.equal(context.showAward(10), true);
    finishAward();
    tick(0);
    tick(5000);
  }
  assert.equal(counter.textContent, "700");
  assert.equal(turns.textContent, "7/7");
  assert.equal(button.disabled, true);
  assert.equal(context.showAward(0), false);
  assert.equal(context.descendForPoints(10), false);
  assert.equal(context.descend(100), false);
  assert.equal(counter.textContent, "700");
});

test("a fresh game clears depth, turns, feedback, completion and gold", () => {
  const game = setup();
  game.context.descendForPoints(100);
  game.tick(0);
  game.tick(5000);
  assert.equal(game.styles["root-glow"], true);
  const next = setup();
  assert.equal(next.counter.textContent, "0");
  assert.equal(next.turns.textContent, "0/7");
  assert.equal(next.layer.textContent, "Hardware");
  assert.equal(next.button.disabled, false);
  assert.equal(next.landmarks.arrived, false);
  assert.ok(!next.award.textContent && !next.styles["root-glow"]);
});

test("invalid control entries leave feedback, turns and depth untouched", () => {
  const { points, click, counter, turns, award, button } = setup();
  assert.equal(points.max, 100);
  for (const value of [NaN, -1, 1.5, 101]) {
    points.valueAsNumber = value;
    let checked = false;
    points.reportValidity = () => { checked = true; return false; };
    click();
    assert.equal(checked, true);
    assert.equal(turns.textContent, "0/7");
    assert.equal(counter.textContent, "0");
    assert.equal(button.disabled, false);
    assert.ok(!award.textContent);
  }
});

test("saved depth skips replay and progression waits for feedback and motion", () => {
  const { context, counter, tick, finishAward } = setup();
  context.restoreDescent({completed_turns: 2, total_score: 185, turns: [{points:100}, {points:85}]});
  assert.equal(counter.textContent, "1850");
  let finished = 0;
  context.showAward(10, () => finished++);
  finishAward();
  tick(0);
  assert.equal(finished, 0);
  tick(12000);
  assert.equal(counter.textContent, "1950");
  assert.equal(finished, 1);
  context.showAward(0, () => finished++);
  assert.equal(finished, 1);
  finishAward();
  assert.equal(finished, 2);
});
