const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function setup() {
  const form = new EventTarget();
  const status = { textContent: "Preview hint" };
  form.querySelector = (selector) => {
    assert.equal(selector, "#answer-status");
    return status;
  };
  const document = {
    querySelector(selector) {
      assert.equal(selector, "#question");
      return form;
    }
  };
  const filename = path.resolve(__dirname, "../static/question.js");
  vm.runInNewContext(fs.readFileSync(filename, "utf8"), { document }, { filename });
  return { form, status };
}

test("form submission prevents navigation and reports local feedback", () => {
  const { form, status } = setup();
  const submit = new Event("submit", { cancelable: true });
  form.dispatchEvent(submit);
  assert.equal(submit.defaultPrevented, true);
  assert.match(status.textContent, /Submitted locally/);
});

test("editing clears stale feedback and allows another submission", () => {
  const { form, status } = setup();
  form.dispatchEvent(new Event("submit"));
  form.dispatchEvent(new Event("input"));
  assert.equal(status.textContent, "Preview hint");
  form.dispatchEvent(new Event("submit"));
  assert.match(status.textContent, /No answer was sent or scored/);
});
