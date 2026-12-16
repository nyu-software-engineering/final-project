// The homepage loads this script only after authenticated entry into Hardware.
(() => {
  const form = document.querySelector("#question");
  const field = selector => form.querySelector(selector);
  const answer = field("#answer");
  const submit = field('[type="submit"]');
  const status = field("#answer-status");
  const timer = field("#countdown");
  const retry = field("#question-action");
  const score = field("#score");
  const prompt = field("#prompt");
  const progress = field("#round-progress");
  const settled = new Set();
  let base;
  let round;
  let interval;

  function lock(locked) {
    answer.disabled = submit.disabled = locked;
  }

  function message(text, error = false) {
    status.textContent = text;
    status.classList.toggle("error", error);
  }

  function tick() {
    const seconds = Math.max(0, Math.ceil((Date.parse(round.deadline) - Date.now()) / 1000));
    const pad = value => String(value).padStart(2, "0");
    timer.textContent = pad(Math.floor(seconds / 60)) + ":" + pad(seconds % 60);
    timer.classList.toggle("urgent", seconds <= 5);
    if (!seconds) requestTurn(round.round_number);
  }

  function finish(receipt) {
    field(".answer-row").hidden = true;
    field(".results").hidden = false;
    prompt.textContent = receipt.outcome === "won" ? "Descent complete — You won!" : "Descent complete — You lost";
    message("Final score: " + receipt.total_score + " · Depth: " +
      (receipt.total_score * settings.metersPerPoint).toLocaleString("en-US") + " m");
    field(".results a").focus();
  }

  async function present(receipt, number) {
    if (receipt.kind !== "receipt" || !receipt.turn_id ||
        (round && receipt.turn_id !== round.turn_id) ||
        !Number.isInteger(receipt.total_score) || !Number.isInteger(receipt.points) ||
        (number === settings.questions
          ? !["won", "lost"].includes(receipt.outcome)
          : receipt.outcome !== "playing")) {
      throw new Error("Invalid receipt");
    }
    const restoredFinal = number === settings.questions && settled.size === number;
    if (settled.has(receipt.turn_id) !== restoredFinal) throw new Error("Stale receipt");
    if (!restoredFinal) {
      score.textContent = String(receipt.total_score);
      message("+" + receipt.points + " points");
      await new Promise((resolve, reject) => {
        if (!showAward(receipt.points, resolve)) reject(new Error("Animation busy"));
      });
      settled.add(receipt.turn_id);
    }
    if (receipt.outcome !== "playing") {
      finish(receipt);
      return;
    }
    round = null;
    answer.value = "";
    await requestTurn(number + 1);
  }

  function failed(resume) {
    message("Could not confirm game progress. Retry to check the server.", true);
    retry.hidden = false;
    retry.onclick = resume;
  }

  async function requestTurn(number, payload) {
    lock(true);
    clearInterval(interval);
    retry.hidden = true;
    progress.textContent = "Question " + number + " of " + settings.questions;
    timer.textContent = "--:--";
    if (!round) prompt.textContent = "Loading question…";
    message(payload ? "Submitting answer…" : "Checking round…");
    try {
      const result = payload
        ? await gameRequest(base + "/answers", payload)
        : await gameRequest(base + "/rounds/" + number + "/open", {});
      if (result.kind === "receipt") {
        await present(result, number);
        return;
      }
      if (payload || result.kind !== "round" || result.round_number !== number ||
          !result.turn_id || !result.prompt || !Number.isFinite(Date.parse(result.deadline))) {
        throw new Error("Invalid round");
      }
      round = result;
      prompt.textContent = round.prompt;
      message("Press Enter or Submit to answer.");
      lock(false);
      answer.focus({ preventScroll: true });
      // A client clock ahead of the server must not cause a tight reopen loop.
      if (Date.parse(round.deadline) <= Date.now()) {
        timer.textContent = "00:00";
        lock(true);
        interval = setInterval(tick, 1000);
      } else {
        interval = setInterval(tick, 250);
        tick();
      }
    } catch {
      failed(() => requestTurn(number));
    }
  }

  form.addEventListener("submit", event => {
    event.preventDefault();
    if (answer.disabled) return;
    tick();
    if (answer.disabled) return;
    if (!answer.value.trim()) {
      message("Enter an answer to continue.", true);
      answer.focus();
      return;
    }
    requestTurn(round.round_number, { turn_id: round.turn_id, answer: answer.value });
  });

  async function start() {
    lock(true);
    retry.hidden = true;
    try {
      const id = history.state?.gameId;
      const state = id ? await gameRequest("/" + encodeURIComponent(id)) : await gameRequest("", {});
      if (!state.session_id || !Array.isArray(state.turns) ||
          state.completed_turns !== state.turns.length) throw new Error("Invalid session");
      history.replaceState({ gameId: state.session_id }, "");
      base = "/" + encodeURIComponent(state.session_id);
      score.textContent = String(state.total_score);
      state.turns.forEach(turn => settled.add(turn.turn_id));
      restoreDescent(state);
      // Reopening the last round recovers its outcome and any pending final write.
      await requestTurn(Math.min(settings.questions, state.completed_turns + 1));
    } catch {
      failed(start);
    }
  }

  start();
})();
