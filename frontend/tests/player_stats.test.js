const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const filename = require.resolve("../static/player_stats.js");
const source = fs.readFileSync(filename, "utf8");

const empty = { total_games_played: 0, highest_score: 0, average_score: 0, total_points_earned: 0 };
const ok = data => ({ ok: true, json: async () => data });

function visit(...responses) {
  const cards = Object.keys(empty).map(id => ({ id }));
  const rows = [];
  const message = {};
  const button = { addEventListener(name, handler) { this[name] = handler; } };
  const table = { hidden: true };
  const tbody = {
    replaceChildren() { rows.length = 0; },
    insertRow() {
      const row = { cells: [], insertCell() {
        const cell = {};
        this.cells.push(cell);
        return cell;
      } };
      rows.push(row);
      return row;
    }
  };
  const elements = { "[role=status]": message, button, table, tbody };
  const urls = [];
  const ready = vm.runInNewContext(source, {
    document: {
      querySelector: key => elements[key],
      querySelectorAll: () => cards
    },
    fetch: async url => {
      urls.push(url);
      return responses.shift();
    }
  }, { filename });
  return { ready, urls, button, table, rows, message, cards };
}

test("loads both resources, rounds averages and highlights tied highs", async () => {
  const stats = { total_games_played: 3, highest_score: 1000,
    average_score: 2000 / 3, total_points_earned: 2000 };
  const games = [1000, 1000, 0].map(total_score =>
    ({ total_score, completed_at: "2026-02-02T12:00:00+00:00" }));
  const page = visit(ok(stats), ok(games));
  assert.match(page.message.textContent, /Loading/);
  await page.ready;
  assert.deepEqual(page.urls, ["/api/sessions/stats", "/api/sessions/history"]);
  assert.deepEqual(page.cards.map(c => c.textContent), ["3", "1,000", "666.67", "2,000"]);
  assert.equal(page.table.hidden, false);
  assert.deepEqual(page.rows.map(r => r.className), ["best", "best", undefined]);
  assert.equal(page.rows[0].cells[0].textContent, "03");
  assert.equal(page.rows[2].cells[2].textContent, "0");
});

test("retry after history failure shows empty state and two decimal zeros", async () => {
  const page = visit(ok(empty), { status: 500 }, ok(empty), ok([]));
  await page.ready;
  assert.equal(page.button.hidden, false);
  assert.match(page.message.textContent, /try again/);
  await page.button.click();
  assert.equal(page.button.hidden, true);
  assert.equal(page.table.hidden, true);
  assert.match(page.message.textContent, /Finish/);
  assert.equal(page.cards[2].textContent, "0.00");
});

test("requires sign in for private results", async () => {
  const page = visit({ status: 401 }, ok([]));
  await page.ready;
  assert.match(page.message.textContent, /Sign in/);
  assert.equal(page.button.hidden, true);
});

test("rejects malformed history before displaying stats", async () => {
  const page = visit(ok(empty), ok([{ total_score: 3, completed_at: "bad" }]));
  await page.ready;
  assert.equal(page.button.hidden, false);
  assert.equal(page.rows.length, 0);
});
