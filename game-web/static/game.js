// htmx does not swap 4xx and 5xx responses, so without this the player sees nothing.
function showError(event) {
  const errorBox = document.getElementById("error-box");
  const status = event.detail.xhr.status;

  // Screen readers announce an alert only if it is visible when its text changes.
  errorBox.hidden = false;
  errorBox.textContent = `Something went wrong (${status}). Try again.`;
}

document.addEventListener("htmx:responseError", showError);
