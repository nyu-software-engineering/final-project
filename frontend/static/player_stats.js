const statusMessage = document.querySelector("[role=status]");
const retry = document.querySelector("button");
const table = document.querySelector("table");
const rows = document.querySelector("tbody");
const cards = document.querySelectorAll("dd");
const points = new Intl.NumberFormat("en-US");
const average = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2, maximumFractionDigits: 2
});
const completed = new Intl.DateTimeFormat("en-US", {
  month: "short", day: "2-digit", year: "numeric"
});

function renderStats(stats, games) {
  if (!Array.isArray(games) ||
      Array.from(cards).some(card => !Number.isFinite(stats[card.id])) ||
      games.some(game => !Number.isFinite(game.total_score) ||
        !Number.isFinite(Date.parse(game.completed_at)))) {
    throw new Error("Invalid session data");
  }

  rows.replaceChildren();
  games.forEach((game, index) => {
    const row = rows.insertRow();
    if (game.total_score === stats.highest_score) row.className = "best";
    row.insertCell().textContent = String(games.length - index).padStart(2, "0");
    row.insertCell().textContent = completed.format(new Date(game.completed_at));
    row.insertCell().textContent = points.format(game.total_score);
  });
  for (const card of cards) {
    const formatter = card.id === "average_score" ? average : points;
    card.textContent = formatter.format(stats[card.id]);
  }
  table.hidden = games.length === 0;
  statusMessage.textContent = table.hidden
    ? "Finish a game to see it here."
    : "Your completed games and scores";
}

async function loadStats() {
  retry.hidden = true;
  statusMessage.textContent = "Loading your stats…";
  try {
    const responses = await Promise.all(["stats", "history"].map(path =>
      fetch("/api/sessions/" + path, { cache: "no-store" })
    ));
    if (responses.some(response => response.status === 401)) {
      statusMessage.textContent = "Sign in to view your stats.";
      return;
    }
    if (responses.some(response => !response.ok)) throw new Error("Request failed");
    const [stats, games] = await Promise.all(responses.map(response => response.json()));
    renderStats(stats, games);
  } catch {
    statusMessage.textContent = "Couldn’t load your stats and game history. Please try again.";
    retry.hidden = false;
  }
}

retry.addEventListener("click", loadStats);
loadStats();
