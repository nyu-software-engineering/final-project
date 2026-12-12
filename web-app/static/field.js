const plant = document.querySelector("#plant");
const field = document.querySelector("#field");
const preview = document.querySelector("#preview");
const hint = document.querySelector("#hint");
const notice = hint.hasAttribute("data-idle") ? "" : hint.textContent;
hint.textContent = notice;
let planting = false;

function moveSeed(event) {
  preview.hidden = event.pointerType === "touch";
  preview.style.transform = `translate(${event.clientX + 4}px, ${event.clientY - 30}px)`;
}

function resetHint() {
  hint.textContent = planting ? hint.dataset.plant : notice;
}

function setPlanting(active) {
  planting = active;
  plant.setAttribute("aria-pressed", String(active));
  plant.textContent = active ? "Cancel" : "Plant";
  for (const tile of field.elements) {
    const action = tile.dataset.action;
    tile.disabled = !action || (active ? action !== "plant" : action === "plant");
  }
  resetHint();
  if (active) {
    document.addEventListener("pointermove", moveSeed);
  } else {
    document.removeEventListener("pointermove", moveSeed);
    preview.hidden = true;
  }
}

for (const button of [plant, ...field.querySelectorAll("[data-action]")]) {
  function showCost() {
    if (!button.disabled) hint.textContent = button.dataset.cost || hint.dataset.plant;
  }
  button.addEventListener("pointerenter", showCost);
  button.addEventListener("focus", showCost);
  button.addEventListener("pointerleave", resetHint);
  button.addEventListener("blur", resetHint);
}

plant.addEventListener("click", (event) => {
  setPlanting(!planting);
  if (planting && event.detail) moveSeed(event);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") setPlanting(false);
});
window.addEventListener("pageshow", (event) => {
  if (event.persisted) setPlanting(false);
});
