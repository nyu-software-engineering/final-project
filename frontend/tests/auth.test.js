const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const path = require("node:path");
const fs = require("node:fs");
const crypto = require("node:crypto");

const filename = path.resolve(__dirname, "../static/auth.js");
const flush = () => new Promise(resolve => setImmediate(resolve));

function setup(home = false) {
  const fields = {};
  const actions = [];
  const state = { username: null, failure: false, code: 200 };
  const nonce = crypto.randomUUID();
  const document = {
    getElementById(id) {
      if (id === "start-descent" && !home) return null;
      return fields[id] ??= new EventTarget();
    }
  };
  async function fetch(url, options) {
    if (state.failure) throw new Error("Offline");
    if (url === "/api/auth/session") {
      return { ok: true, json: async () => ({ username: state.username, csrf_token: nonce }) };
    }
    if (url.startsWith("/api/sessions")) {
      assert.equal(options.mode, "same-origin");
      if (!options.method) return {ok: true, json: async () => url};
    }
    assert.ok(options.headers["X-CSRF-Token"] === nonce);
    assert.equal(options.method, "POST");
    actions.push(url);
    return { ok: state.code < 400, json: async () => url, status: state.code };
  }
  const navigate = url => { state.destination = url; };
  const context = { history: {},
    document, fetch, location: { replace: navigate, assign: navigate }
  };
  vm.runInNewContext(fs.readFileSync(filename, "utf8"), context, { filename });
  return { fields, state, actions, context };
}

test("registration toggles mode and sends one protected request", async () => {
  const { fields, state, actions } = setup();
  await flush();
  assert.equal(fields.access.hidden, false);
  fields["switch-mode"].onclick();
  assert.equal(fields.password.autocomplete, "new-password");
  fields.password.value = crypto.randomUUID();
  fields.access.dispatchEvent(new Event("submit"));
  fields.access.dispatchEvent(new Event("submit"));
  await flush();
  assert.deepEqual(actions, ["/api/auth/register"]);
  assert.ok(!fields.password.value);
  assert.equal(state.destination, "/");
});

test("login rejection and network failure allow retries without retaining passwords", async () => {
  const { fields, state, actions } = setup();
  await flush();
  for (const code of [401, 429]) {
    state.code = code;
    fields.access.dispatchEvent(new Event("submit"));
    await flush();
    assert.equal(fields.enter.disabled, false);
    assert.ok(fields["auth-status"].textContent);
  }
  state.failure = true;
  fields.access.dispatchEvent(new Event("submit"));
  await flush();
  assert.equal(actions.length, 2);
  assert.equal(state.destination, undefined);
  assert.match(fields["auth-status"].textContent, /unavailable/);
});

test("account view supports logout and reports connection errors", async () => {
  const { fields, state, actions } = setup();
  state.username = crypto.randomUUID();
  await flush();
  assert.ok(fields.access.hidden);
  state.failure = true;
  await fields.logout.onclick();
  assert.equal(state.destination, undefined);
  await fields["retry-auth"].onclick();
  assert.equal(fields["retry-auth"].hidden, false);
  state.failure = false;
  await fields.logout.onclick();
  assert.deepEqual(actions, ["/api/auth/logout"]);
  assert.equal(state.destination, "/login");
});

test("start checks identity before allowing the homepage handler", async () => {
  const { fields, state } = setup(true);
  await flush();
  const start = fields["start-descent"];
  let starts = 0;
  start.click = () => start.dispatchEvent(new Event("click"));
  start.addEventListener("click", () => { starts++; });
  start.click();
  await flush();
  assert.equal(state.destination, "/login");
  assert.equal(starts, 0);
  state.username = crypto.randomUUID();
  start.click();
  await flush();
  assert.equal(starts, 1);
});

test("an unavailable API cannot start gameplay", async () => {
  const { fields, state } = setup(true);
  state.username = crypto.randomUUID();
  await flush();
  assert.match(fields.account.textContent, /Log out/);
  state.failure = true;
  fields["start-descent"].dispatchEvent(new Event("click"));
  await flush();
  assert.match(fields["auth-status"].textContent, /unavailable/);
  assert.equal(state.destination, undefined);
});

test("restoration authenticates before session reads and CSRF-protected writes", async () => {
  const { fields, state, context } = setup(true);
  context.history.state = { gameId: "saved" };
  state.username = crypto.randomUUID();
  const start = fields["start-descent"];
  start.click = () => start.dispatchEvent(new Event("click"));
  await flush();
  assert.equal(await context.gameRequest("/saved"), "/api/sessions/saved");
  assert.equal(await context.gameRequest("/saved/answers", {}), "/api/sessions/saved/answers");
  state.code = 403;
  await assert.rejects(context.gameRequest("", {}));
  assert.equal(state.destination, "/login");
});
