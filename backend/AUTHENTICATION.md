# Digital Descent authentication

The production backend entry point is `backend.app:create_app()` with no
arguments. Its identity provider reads the current login session. Test code
can inject a database or a trusted callback in Python. Deployed workers must
use the default factory. No HTTP field or header selects a player.

## Same-origin contract

Serve the frontend and backend under one HTTPS origin. The deployment owner
routes `/api/*` to the backend and page and static requests to the frontend.
Preserve Origin, Cookie, Set-Cookie and X-CSRF-Token. Disable caching of
private responses. Avoid logging request bodies, query strings, authentication
headers, cookies, tokens and response bodies. Keep Flask debug mode off.
Rate limits use the direct peer address. If workers see only a proxy address,
coordinate client address handling with the deployment owner before launch.
Never trust arbitrary forwarded headers.

The backend needs these runtime environment variables:

- `PUBLIC_ORIGIN` is the exact public HTTPS origin, including a nondefault
  port if applicable, without a path or trailing slash.
- `AUTH_SESSION_KEY` must be generated from at least 32 random bytes. Use
  the same value across workers. Rotating it invalidates all login sessions.
- `MONGO_URI` and `MONGO_DB_NAME` use the existing backend configuration.
- Leave `AUTH_LOCAL_DEV` unset in production. Plain HTTP requires both
  explicit local mode and a loopback origin.

Humans configure production secrets through the team's secret management
process. Keep them out of frontend settings, source files, images and logs.

## Database and session lifetime

The backend needs read/write and index creation privileges on its database.
The users collection uses the unique normalized lowercase public handle as
`_id` and stores the encoded Argon2id hash. Handles are immutable, limited
to 3–24 ASCII letters, digits or underscores, and visible on the leaderboard.
Passwords accept 15–128 characters without trimming. Use a fresh database
for a new installation. Registration rejects handles attached to historical game owners.
Coordinate migration of those reserved names before rollout.

The auth_sessions collection stores keyed digests of random cookie values,
the owner (null before login), creation and activity dates, and expiry.
A TTL index on expires_at removes stale records. The server checks the
30-minute idle and eight-hour absolute limits independently on every request.
Rate counters in the same collection expire automatically. Per five-minute
window, the limits are 120 new anonymous sessions per peer, 60 authentication
attempts per peer and 10 per normalized handle. Size worker concurrency for
Argon2 memory cost and test limits behind the intended proxy.

## Browser interaction

1. GET `/api/auth/session` returns username (or null) and csrf_token.
   The browser retains the HttpOnly SameSite=Lax cookie. Production uses
   the Secure, host-only `__Host-dd_session` cookie.
2. Send the CSRF value in X-CSRF-Token with every state-changing request,
   including game requests. The browser supplies Origin. Store the token
   only in memory. Never put credentials or tokens in a URL.
3. POST `/api/auth/register` or `/api/auth/login` with JSON username and
   password. Success rotates the session and returns the new status and
   CSRF token. Registration signs the player in.
4. POST `/api/auth/logout` with the current token. A 204 response confirms
   revocation. Refresh status after expiry or a CSRF failure. Do not
   automatically replay game creation or other ambiguous writes.

Start Descent uses the authenticated gameplay API. Reloading the game tab
restores the saved session ID and reads progress from the server.

## Local Chrome verification

Use a running loopback MongoDB instance. From the repository root install
the backend requirements in the isolated environment. This development-only
example uses one loopback listener for the two WSGI apps, a separate local
database, and an ephemeral key that is never printed. Restarting signs out
all local clients. Accounts persist in the development database. Use only
throwaway test accounts. Do not use this launcher in production.

```sh
python3 -m pip --python .venv/bin/python install -r backend/requirements.txt
.venv/bin/python - <<'PY'
import os
import secrets
from werkzeug.serving import run_simple
from backend.app import create_app
from frontend.app import app as pages

os.environ.update(
    PUBLIC_ORIGIN="http://127.0.0.1:5050",
    AUTH_LOCAL_DEV="1",
    AUTH_SESSION_KEY=secrets.token_hex(32),
    MONGO_URI="mongodb://127.0.0.1:27017",
    MONGO_DB_NAME="digital_descent_auth_dev",
)
api = create_app()

def local(environ, start_response):
    app = api if environ["PATH_INFO"].startswith("/api/") else pages
    return app(environ, start_response)

run_simple("127.0.0.1", 5050, local)
PY
```

Open http://127.0.0.1:5050/login using the exact host shown. Register,
start a descent, answer a question, refresh and let one round expire. Finish
seven rounds and check the result against Player Stats and the leaderboard.
Return home, select Account / Log out and log out.
Confirm Start Descent requires login, then sign back in.

Run the isolated MongoDB checks in a second terminal. They create unique
test databases and remove them on completion. The game test waits for a
real timeout.

```sh
RUN_AUTH_MONGO=1 RUN_GAME_MONGO=1 RUN_DEADLINE_MONGO=1 .venv/bin/python -m pytest frontend tests --tb=no
node --test frontend/tests/*.test.js
```
