// Same-origin only. Session cookies remain HttpOnly and CSRF stays in memory.
(() => {
  const byId = id => document.getElementById(id);
  const status = byId("auth-status");
  const start = byId("start-descent");
  const form = byId("access");
  const errorText = "Session unavailable. Check the connection and retry.";

  async function session() {
    const response = await fetch("/api/auth/session", { cache: "no-store", mode: "same-origin", redirect: "error" });
    if (!response.ok) throw new Error("Session unavailable");
    const data = await response.json();
    if (!data.csrf_token) throw new Error("Missing request verification");
    return data;
  }

  async function post(action, data) {
    const current = await session();
    return fetch("/api/auth/" + action, {
      method: "POST", mode: "same-origin", redirect: "error",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": current.csrf_token },
      body: JSON.stringify(data)
    });
  }

  if (start) {
    let ready = false;
    // Check again immediately before handing the click to the existing animation.
    start.addEventListener("click", async event => {
      if (ready) return;
      event.stopImmediatePropagation();
      start.disabled = true;
      try {
        const current = await session();
        if (!current.username) {
          location.assign("/login");
          return;
        }
        // Capture the CSRF proof for this login only. Never persist it.
        globalThis.gameRequest = async (path, body) => {
          const options = { cache: "no-store", mode: "same-origin", redirect: "error" };
          if (body !== undefined) {
            options.method = "POST";
            options.headers = { "Content-Type": "application/json", "X-CSRF-Token": current.csrf_token };
            options.body = JSON.stringify(body);
          }
          const response = await fetch("/api/sessions" + path, options);
          if (response.status === 401 || response.status === 403) location.assign("/login");
          if (!response.ok) throw new Error("Game request failed");
          return response.json();
        };
        ready = true;
        start.disabled = false;
        start.click();
      } catch {
        status.textContent = errorText;
        start.disabled = false;
      }
    }, true);
    session().then(data => {
      if (data.username) {
        byId("account").textContent = "Account / Log out";
        status.textContent = "Signed in as " + data.username;
      } else {
        status.textContent = "Sign in to start your descent.";
      }
    }).catch(() => { status.textContent = errorText; })
      .finally(() => {
        start.disabled = false;
        if (globalThis.history?.state?.gameId) start.click();
      });
    return;
  }

  const password = byId("password");
  const enter = byId("enter");
  const toggle = byId("switch-mode");
  const logout = byId("logout");
  const retry = byId("retry-auth");
  let registering = false;
  async function refresh() {
    retry.hidden = true;
    try {
      const { username } = await session();
      form.hidden = Boolean(username);
      logout.hidden = byId("continue").hidden = !username;
      status.textContent = username ? "Signed in as " + username : "";
    } catch {
      status.textContent = errorText;
      retry.hidden = false;
    }
  }
  retry.onclick = refresh;
  toggle.onclick = () => {
    registering = !registering;
    password.value = "";
    password.autocomplete = registering ? "new-password" : "current-password";
    toggle.textContent = registering ? "Back to sign in" : "Create account";
    enter.textContent = registering ? "Register and enter" : "Enter system";
    status.textContent = "";
  };
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (enter.disabled) return;
    enter.disabled = toggle.disabled = true;
    status.textContent = "Checking access…";
    try {
      const response = await post(registering ? "register" : "login", {
        username: byId("username").value, password: password.value
      });
      if (response.ok) location.replace("/");
      else if (response.status === 429) status.textContent = "Too many attempts. Try again later.";
      else status.textContent = "Unable to sign in or register. Check your details.";
    } catch {
      status.textContent = errorText;
    } finally {
      password.value = "";
      enter.disabled = toggle.disabled = false;
    }
  });
  logout.onclick = async () => {
    logout.disabled = true;
    try {
      if (!(await post("logout", {})).ok) throw new Error("Logout failed");
      location.replace("/login");
    } catch {
      status.textContent = "Logout could not be confirmed. Please retry.";
      logout.disabled = false;
    }
  };
  refresh();
})();
