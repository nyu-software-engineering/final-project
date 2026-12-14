// htmx does not swap 4xx and 5xx responses, so without these the player sees nothing.
function showError(message) {
  const errorBox = document.getElementById("error-box");

  // Screen readers announce an alert only if it is visible when its text changes.
  errorBox.hidden = false;
  errorBox.textContent = message;
}

function showResponseError(event) {
  showError(`Something went wrong (${event.detail.xhr.status}). Try again.`);
}

function showSendError() {
  showError("Could not reach the server. Check your connection and try again.");
}

// Only a success clears the last error. Clearing before every request would make
// the box flicker on screens that poll while the server is down.
function hideErrorAfterSuccess(event) {
  if (event.detail.successful !== true) {
    return;
  }

  const errorBox = document.getElementById("error-box");
  errorBox.hidden = true;
  errorBox.textContent = "";
}

document.addEventListener("htmx:responseError", showResponseError);
document.addEventListener("htmx:sendError", showSendError);
document.addEventListener("htmx:afterRequest", hideErrorAfterSuccess);
