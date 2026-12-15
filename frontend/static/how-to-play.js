const gameHelp = document.querySelector("#game-help");
document.querySelector("#open-help").addEventListener("click", () => {
  gameHelp.showModal();
});

for (const button of gameHelp.querySelectorAll("button")) {
  button.addEventListener("click", () => gameHelp.close());
}
