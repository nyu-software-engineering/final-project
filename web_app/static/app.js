const form = document.querySelector("#trip-form");
const button = form.querySelector("button");
const lockedPlace = document.querySelector("#locked-place");
const placesStatus = document.querySelector("#places-status");
const status = document.querySelector("#status");
const results = document.querySelector("#results");
const summary = document.querySelector("#summary");
const stops = document.querySelector("#stops");

const currency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

function money(cents) {
  return currency.format(cents / 100);
}

async function loadPlaces() {
  try {
    const response = await fetch(form.dataset.placesUrl);
    if (!response.ok) {
      throw new Error("Could not load the place catalog.");
    }

    const { places } = await response.json();
    lockedPlace.append(...places.map((place) => new Option(place.name, place.id)));
    lockedPlace.disabled = false;
    placesStatus.textContent = "";
    placesStatus.hidden = true;
  } catch {
    placesStatus.textContent = "Could not load places. Refresh to try again.";
  }
}

function renderItinerary(itinerary) {
  summary.textContent =
    `${itinerary.total_minutes} minutes · ` +
    `${money(itinerary.total_cost_cents)} estimated`;

  stops.replaceChildren();

  for (const stop of itinerary.stops) {
    const item = document.createElement("li");
    const title = document.createElement("h3");
    const details = document.createElement("p");

    title.textContent = stop.place.name;
    details.textContent =
      `${stop.walk_minutes} min walk · ` +
      `${stop.place.visit_minutes} min visit · ` +
      money(stop.place.cost_cents);

    item.append(title, details);
    stops.append(item);
  }

  results.hidden = false;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const fields = new FormData(form);
  const payload = {
    time_limit_minutes: Number(fields.get("time_limit_minutes")),
    budget_cents: Math.round(Number(fields.get("budget")) * 100),
    preferred_categories: fields.getAll("interests"),
  };
  const lockedPlaceId = fields.get("locked_place_id");
  if (lockedPlaceId) {
    payload.locked_place_id = lockedPlaceId;
  }

  button.disabled = true;
  button.textContent = "Planning…";
  status.textContent = "Finding a walk for you…";
  results.hidden = true;

  try {
    const response = await fetch(form.dataset.generateUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const data = await response.json();

    if (!response.ok) {
      status.textContent =
        data.error || "Could not generate a walk. Please try again.";
      return;
    }

    renderItinerary(data.itinerary);
    status.textContent = "Your walk is ready.";
  } catch {
    status.textContent =
      "Could not load your walk. Please check your connection and try again.";
  } finally {
    button.disabled = false;
    button.textContent = "Generate walk";
  }
});

loadPlaces();
