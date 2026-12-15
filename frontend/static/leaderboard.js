const message = document.querySelector("[role=status]");
const retry = document.querySelector("button");
const table = document.querySelector("table");
const rows = document.querySelector("tbody");

async function loadScores() {
  retry.hidden = true;
  message.textContent = "Loading scores…";
  try {
    const response = await fetch("/api/sessions/leaderboard", { cache: "no-store" });
    if (response.status === 401) {
      message.textContent = "Sign in to view the leaderboard.";
      return;
    }
    if (response.status === 404) {
      message.textContent = "The leaderboard API is unavailable in this preview.";
      return;
    }
    if (!response.ok) throw new Error("Scores unavailable");
    const scores = await response.json();
    if (!Array.isArray(scores)) throw new Error("Invalid response");
    if (!scores.length) {
      message.textContent = "No scores yet. Finish a game to appear here.";
      return;
    }
    rows.replaceChildren();
    for (const { rank, user_id, score } of scores) {
      const row = rows.insertRow();
      row.dataset.rank = rank;
      for (const value of [rank, user_id, score]) {
        row.insertCell().textContent = value;
      }
    }
    message.hidden = true;
    table.hidden = false;
  } catch {
    message.textContent = "Couldn’t load the leaderboard. Please try again.";
    retry.hidden = false;
  }
}

retry.addEventListener("click", loadScores);
loadScores();
