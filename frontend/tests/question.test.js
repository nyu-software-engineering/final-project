const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");

const filename = path.resolve(__dirname, "../static/question.js");
const flush = () => new Promise(resolve => setImmediate(resolve));
const session = (n = 0) => ({
  session_id: "saved", completed_turns: n, total_score: n * 10,
  turns: Array.from({length: n}, (_, i) => ({turn_id: String(i+1), points: 10}))
});
const round = n => ({
  kind: "round", round_number: n, turn_id: String(n), prompt: "Prompt " + n,
  deadline: new Date(20000).toISOString()
});
const receipt = (n, points, total, outcome = "playing") => ({
  kind: "receipt", turn_id: String(n), points, total_score: total, outcome
});

async function setup(responses, resume = false) {
  const form = new EventTarget();
  const nodes = {};
  form.querySelector = key => nodes[key] ??= {
    value: "", classList: {toggle() {}}, focus() {}
  };
  const game = {
    nodes, calls: [], awards: [], now: 0,
    submit(value) {
      nodes["#answer"].value = value;
      form.dispatchEvent(new Event("submit"));
    }
  };
  const history = {state: resume ? {gameId:"saved"} : null, replaceState(s) {this.state=s;}};
  vm.runInNewContext(fs.readFileSync(filename, "utf8"), {
    document: {querySelector: () => form}, history,
    settings: {questions:7, metersPerPoint:10},
    Date: class extends Date { static now() { return game.now; } },
    setInterval(fn) { game.tick = fn; return fn; },
    clearInterval() { game.tick = null; },
    async gameRequest(url, data) {
      game.calls.push([url, data && JSON.parse(JSON.stringify(data))]);
      const result = responses.shift();
      if (!result) throw new Error("Offline");
      return result;
    },
    restoreDescent(state) { game.restored = state; },
    showAward(points, done) {
      game.awards.push(points);
      game.finish = done;
      return true;
    }
  }, {filename});
  await flush();
  game.history = history;
  return game;
}

test("seven rounds use server receipts once, waiting for each animation", async () => {
  const responses = [session()];
  for (let n = 1; n <= 7; n++) {
    responses.push(round(n), receipt(n, 100, n*100, n === 7 ? "won" : "playing"));
  }
  const g = await setup(responses);
  assert.deepEqual(g.calls[0], ["", {}]);
  assert.equal(g.history.state.gameId, "saved");
  assert.equal(g.nodes["#countdown"].textContent, "00:20");
  g.submit(" ");
  assert.match(g.nodes["#answer-status"].textContent, /Enter an answer/);
  for (let n = 1; n <= 7; n++) {
    assert.equal(g.nodes["#prompt"].textContent, "Prompt " + n);
    assert.deepEqual(g.calls.at(-1), ["/saved/rounds/"+n+"/open", {}]);
    g.submit("text");
    g.submit("again");
    await flush();
    assert.deepEqual(g.calls.at(-1), ["/saved/answers", {turn_id:String(n), answer:"text"}]);
    assert.equal(g.nodes["#score"].textContent, String(n*100));
    assert.equal(g.awards.length, n);
    g.finish();
    await flush();
  }
  assert.match(g.nodes["#prompt"].textContent, /won/);
  assert.match(g.nodes["#answer-status"].textContent, /700 .*7,000 m/);
  assert.equal(g.nodes[".results"].hidden, false);
  assert.equal(g.calls.length, 15);
});

test("refresh restores saved turns, expiry reopens until server settles", async () => {
  const g = await setup([session(5), round(6), round(6), receipt(6,0,50), round(7)], true);
  assert.deepEqual(g.calls[0], ["/saved", undefined]);
  assert.equal(g.restored.total_score, 50);
  g.now = 21000;
  g.tick();
  await flush();
  assert.ok(g.nodes["#answer"].disabled);
  g.tick();
  await flush();
  assert.deepEqual(g.awards, [0]);
  g.finish();
  await flush();
  assert.equal(g.nodes["#round-progress"].textContent, "Question 7 of 7");
  assert.ok(g.calls.every(([url]) => !url.endsWith("answers")));
});

test("a completed refresh restores loss without awarding another turn", async () => {
  const g = await setup([session(7), receipt(7,10,70,"lost")], true);
  assert.deepEqual(g.awards, []);
  assert.match(g.nodes["#prompt"].textContent, /lost/);
  assert.equal(g.nodes[".answer-row"].hidden, true);
});

test("lost answer response recovers by reopening without resubmission", async () => {
  const g = await setup([null, session(), round(1), null, receipt(2,10,10), receipt(1,10,10)]);
  const retry = g.nodes["#question-action"];
  assert.equal(retry.hidden, false);
  await retry.onclick();
  g.submit("text");
  await flush();
  await retry.onclick();
  assert.equal(retry.hidden, false);
  assert.deepEqual(g.awards, []);
  retry.onclick();
  await flush();
  assert.deepEqual(g.awards, [10]);
  assert.equal(g.calls.filter(([url]) => url.endsWith("/answers")).length, 1);
});

test("malformed round and already-awarded receipt cannot advance the game", async () => {
  const g = await setup([session(1), round(3), receipt(1,10,10), round(2)], true);
  const retry = g.nodes["#question-action"];
  assert.equal(retry.hidden, false);
  await retry.onclick();
  assert.equal(retry.hidden, false);
  assert.deepEqual(g.awards, []);
  await retry.onclick();
  assert.equal(g.nodes["#prompt"].textContent, "Prompt 2");
  assert.equal(g.nodes["#answer"].disabled, false);
});
