const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

async function visit(...responses) {
  const rows = [];
  const message = {};
  const table = { hidden: true };
  const button = { addEventListener(event, handler) { this[event] = handler; } };
  const elements = {
    "[role=status]": message, button, table,
    tbody: {
      replaceChildren() { rows.length = 0; },
      insertRow() {
        const cells = [];
        rows.push(cells);
        return { dataset: {}, insertCell() {
          const cell = {};
          cells.push(cell);
          return cell;
        } };
      }
    }
  };
  const urls = [];
  const file = path.resolve(__dirname, "../static/leaderboard.js");
  await vm.runInNewContext(fs.readFileSync(file, "utf8"), {
    document: { querySelector: selector => elements[selector] },
    fetch: async url => {
      urls.push(url);
      return responses.shift();
    }
  }, { filename: file });
  return { rows, message, table, button, urls };
}

test("renders API ranks and player IDs as plain text", async () => {
  const scores = [
    { rank: 1, user_id: "<player>", score: 10 },
    { rank: 1, user_id: "sam", score: 10 }
  ];
  const page = await visit({ ok: true, json: async () => scores });
  assert.deepEqual(page.urls, ["/api/sessions/leaderboard"]);
  assert.equal(page.table.hidden, false);
  assert.deepEqual(page.rows.map(row => row.map(cell => cell.textContent)),
    [[1, "<player>", 10], [1, "sam", 10]]);
});

test("distinguishes signed-out players from an empty leaderboard", async () => {
  const denied = await visit({ status: 401 });
  assert.match(denied.message.textContent, /Sign in/);
  assert.equal(denied.table.hidden, true);
  const empty = await visit({ ok: true, json: async () => [] });
  assert.match(empty.message.textContent, /No scores/);
});

test("retry requests fresh rankings after a server failure", async () => {
  const page = await visit({ status: 503 }, { ok: true, json: async () => [] });
  assert.equal(page.button.hidden, false);
  await page.button.click();
  assert.equal(page.button.hidden, true);
  assert.match(page.message.textContent, /No scores/);
});

test("explains when the preview has no session API", async () => {
  const page = await visit({ status: 404 });
  assert.match(page.message.textContent, /unavailable in this preview/);
  assert.equal(page.table.hidden, true);
});
