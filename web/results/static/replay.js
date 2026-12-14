(function () {
  var frames = JSON.parse(document.getElementById("replay-data").textContent);
  var index = 0;

  function el(id) {
    return document.getElementById(id);
  }

  function make(tag, className, text) {
    var node = document.createElement(tag);
    node.className = className || "";
    node.textContent = text || "";
    return node;
  }

  function cardNode(card) {
    return make("span", card.red ? "rs-card rs-red" : "rs-card", card.rank + card.suit);
  }

  function render() {
    var frame = frames[index];
    el("replay-street").textContent = frame.street.charAt(0).toUpperCase() + frame.street.slice(1);
    el("replay-pot").textContent = frame.pot;
    el("replay-text").textContent = frame.text;
    el("replay-reason").textContent = frame.reason ? "Reason: " + frame.reason : "";
    el("replay-counter").textContent = "Step " + (index + 1) + " of " + frames.length;

    var board = el("replay-board");
    board.replaceChildren();
    frame.board.forEach(function (card) {
      board.appendChild(cardNode(card));
    });

    var seats = el("replay-seats");
    seats.replaceChildren();
    frame.seats.forEach(function (seat) {
      var box = make("div", "rs-seat");
      if (seat.folded) box.classList.add("folded");
      if (seat.bot_id === frame.actor) box.classList.add("acting");
      if (seat.winner) box.classList.add("winner");
      box.appendChild(make("b", "", seat.name + (seat.button ? " (D)" : "")));
      var hole = make("div");
      seat.cards.forEach(function (card) {
        hole.appendChild(cardNode(card));
      });
      box.appendChild(hole);
      box.appendChild(make("div", "", "Stack: " + seat.stack + (seat.bet ? " | Bet: " + seat.bet : "")));
      seats.appendChild(box);
    });
  }

  function go(next) {
    index = Math.max(0, Math.min(frames.length - 1, next));
    render();
  }

  el("replay-first").onclick = function () { go(0); };
  el("replay-prev").onclick = function () { go(index - 1); };
  el("replay-next").onclick = function () { go(index + 1); };
  el("replay-last").onclick = function () { go(frames.length - 1); };
  render();
})();
