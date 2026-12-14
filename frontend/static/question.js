// A native form handles both Enter and button activation.
const questionForm = document.querySelector("#question");
const answerStatus = questionForm.querySelector("#answer-status");
const initialHint = answerStatus.textContent;

questionForm.addEventListener("submit", (event) => {
  event.preventDefault();
  answerStatus.textContent = "Submitted locally. No answer was sent or scored.";
});

questionForm.addEventListener("input", () => {
  answerStatus.textContent = initialHint;
});
