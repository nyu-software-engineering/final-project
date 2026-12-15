# Player preferences

Use the signed-in browser session on the same origin. GET returns the full
settings object. PUT or PATCH updates only the supplied keys and returns the
updated settings. Sensitivity is an integer from 0 to 100. The input method
is either `voice` or `keyboard`.

```js
const current = await fetch("/api/preferences");
if (!current.ok) throw new Error(await current.text());
const settings = await current.json();
const updated = await fetch("/api/preferences", {
  method: "PATCH",
  headers: {"Content-Type": "application/json"},
  body: JSON.stringify({preferred_input_method: "keyboard", microphone_sensitivity: 50})
});
if (!updated.ok) throw new Error(await updated.text());
```

Do not send a player ID. Invalid settings return 400, anonymous requests 401,
missing players 404 and non-JSON writes 415.
