const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function setup(reduced, animations) {
  const scripts = [];
  const classes = new Set(["booting"]);
  const start = new EventTarget();
  const home = { getAnimations: animations, remove() { this.removed = true; } };
  const game = { focus() { this.focused = true; } };
  const question = {};
  const status = {};
  const help = {
    textContent: "How to Play",
    setAttribute(key, value) { this[key] = value; }
  };
  const back = new EventTarget();
  const state = { done: false, prompts: 0, reloads: 0, approve: false };
  const slot = { append(node) { this.child = node; } };
  const elements = {
    "#homepage": home, "#start-descent": start, main: game, "#question": question,
    "#back-home": back, "#open-help": help, "#play-help": slot, "#answer-status": status
  };
  const document = {
    currentScript: { dataset: { questionSrc: "/static/question.js" } },
    querySelector(selector) {
      assert.ok(selector in elements, "Intro must not access gameplay state");
      return elements[selector];
    },
    createElement(tag) {
      assert.equal(tag, "script");
      return new EventTarget();
    },
    body: {
      append(script) { scripts.push(script); },
      classList: {
        add(name) { classes.add(name); },
        remove(...names) { names.forEach(name => classes.delete(name)); }
      }
    }
  };
  const filename = path.resolve(__dirname, "../static/homepage.js");
  vm.runInNewContext(fs.readFileSync(filename, "utf8"), {
    window: {
      confirm() { state.prompts++; return state.approve; },
      location: { reload() { state.reloads++; } }
    },
    gameOver: () => state.done, showingAward: false, moving: false,
    document, matchMedia: () => ({ matches: reduced })
  }, { filename });
  return { back, state, scripts, home, game, question, status, classes, slot, help,
    click: () => start.dispatchEvent(new Event("click")) };
}

test("only one entry runs and question logic waits for landing", async () => {
  let land;
  const finished = new Promise(resolve => { land = resolve; });
  const ui = setup(false, () => [{ animationName: "enter-system", finished }]);
  assert.ok(ui.game.inert && ui.question.inert);
  ui.click();
  ui.click();
  assert.ok(ui.classes.has("entering") && ui.home.inert);
  assert.equal(ui.scripts.length, 0);
  assert.ok(ui.game.inert && ui.question.inert);
  land();
  await finished;
  assert.equal(ui.classes.size, 0);
  assert.ok(ui.home.removed && ui.game.focused && !ui.game.inert);
  assert.equal(ui.slot.child, ui.help);
  assert.equal(ui.scripts.length, 1);
  assert.equal(ui.scripts[0].src, "/static/question.js");
  assert.ok(ui.question.inert);
  ui.scripts[0].dispatchEvent(new Event("load"));
  assert.equal(ui.question.inert, false);
});

test("reduced motion and unavailable effects enter immediately", () => {
  for (const ui of [setup(true, assert.fail), setup(false), setup(false, () => [])]) {
    ui.click();
    assert.equal(ui.game.inert, false);
    assert.equal(ui.scripts.length, 1);
  }
});

test("cancelled animation releases the game and script failure keeps answers inert", async () => {
  const finished = Promise.reject(new Error("motion preference changed"));
  const ui = setup(false, () => [{ animationName: "enter-system", finished }]);
  ui.click();
  await Promise.resolve();
  assert.equal(ui.game.inert, false);
  ui.scripts[0].dispatchEvent(new Event("error"));
  assert.ok(ui.question.inert);
  assert.match(ui.status.textContent, /Reload/);
});

test("help keeps its homepage label until the same control moves into Hardware", () => {
  const ui = setup(true);
  assert.equal(ui.help.textContent, "How to Play");
  ui.click();
  assert.equal(ui.slot.child, ui.help);
  assert.equal(ui.help.textContent, "?");
  assert.equal(ui.help["aria-label"], "How to Play");
});

test("cancel preserves the game, confirm returns home, finished games skip confirmation", () => {
  const ui = setup(true);
  ui.click();
  const goBack = () => ui.back.dispatchEvent(new Event("click"));
  goBack();
  assert.equal(ui.state.reloads, 0);
  assert.equal(ui.state.prompts, 1);
  ui.state.approve = true;
  goBack();
  assert.equal(ui.state.reloads, 1);
  ui.state.done = true;
  goBack();
  assert.equal(ui.state.reloads, 2);
  assert.equal(ui.state.prompts, 2);
});
