(() => {
  const home = document.querySelector("#homepage");
  const start = document.querySelector("#start-descent");
  const game = document.querySelector("main");
  const question = document.querySelector("#question");
  const questionSrc = document.currentScript.dataset.questionSrc;
  game.inert = question.inert = true;

  function enterHardware() {
    const help = document.querySelector("#open-help");
    help.title = help.textContent;
    help.setAttribute("aria-label", help.textContent);
    help.textContent = "?";
    document.querySelector("#play-help").append(help);

    document.querySelector("#back-home").addEventListener("click", () => {
      // The last turn counts as complete before its award and descent finish.
      const active = !gameOver() || showingAward || moving;
      if (active && !window.confirm("Return to the homepage? Your current progress will be lost.")) {
        return;
      }
      window.history?.replaceState(null, "");
      window.location.reload();
    });
    home.remove();
    document.body.classList.remove("booting", "entering");
    game.inert = false;
    // Load question logic only when the player can see and use the game.
    const script = document.createElement("script");
    script.src = questionSrc;
    script.addEventListener("load", () => { question.inert = false; });
    script.addEventListener("error", () => {
      document.querySelector("#answer-status").textContent = "Question unavailable. Reload to retry.";
    });
    document.body.append(script);
    game.tabIndex = -1;
    game.focus({ preventScroll: true });
  }

  start.addEventListener("click", () => {
    home.inert = true;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      enterHardware();
      return;
    }
    document.body.classList.add("entering");
    // Only wait for the finite entrance effect, never the looping cursor.
    const entry = home.getAnimations?.().find(effect => effect.animationName === "enter-system");
    if (entry) entry.finished.then(enterHardware, enterHardware);
    else enterHardware();
  }, { once: true });
})();
