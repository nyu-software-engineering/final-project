const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

test("both close controls allow reopening without accessing gameplay", () => {
  const trigger = new EventTarget();
  const buttons = [new EventTarget(), new EventTarget()];
  const dialog = {
    querySelectorAll(selector) {
      assert.equal(selector, "button");
      return buttons;
    },
    showModal() { this.open = true; },
    close() { this.open = false; }
  };
  const document = {
    querySelector(selector) {
      return { "#open-help": trigger, "#game-help": dialog }[selector];
    }
  };
  const filename = path.resolve(__dirname, "../static/how-to-play.js");
  vm.runInNewContext(fs.readFileSync(filename, "utf8"), { document }, { filename });
  for (const button of buttons) {
    trigger.dispatchEvent(new Event("click"));
    assert.equal(dialog.open, true);
    button.dispatchEvent(new Event("click"));
    assert.equal(dialog.open, false);
  }
});
