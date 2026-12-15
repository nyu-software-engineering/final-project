# Digital Descent engine integration

The engine runs inside the Python backend. Session creation, authentication,
HTTP handlers, durable storage and browser rendering belong to their existing
owners. This package supplies the callable rules and scoring API.

## Backend adapter

Construct a `PlayerGame(session_id, authenticated_user_id, repository, deadlines)`
per request. Supply the trusted user identity from the host, use the existing
`SessionRepository`, and scope play to a session created for this engine.
Every operation loads the session with an owner filter. The engine uses only
the stored turns to compute round order, totals and the final outcome.
Keep v1's prompt order, answer keys, clock rules and win threshold stable
for v1 sessions when introducing future versions.

Implement the two methods of `DeadlineStore` using a durable store shared by
all workers. `get(turn_id)` returns the original timezone-aware UTC datetime
or `None`. `get_or_create(turn_id, proposed)` atomically inserts only if
absent and returns the **stored** deadline, including its storage precision.
For example, use a unique document ID, insert-once semantics and a primary
read on duplicate key. Keep the record through the session's lifetime.
The turn ID contains the session UUID, rules version and round number.
An in-process dictionary suffices only for tests.

Suggested HTTP mapping for the route owner (routes still need registration):

| Action | Request | Successful response |
| --- | --- | --- |
| Start | Existing `POST /api/sessions` with `{}` | Existing session ID |
| Open, resume or check timeout | `POST /api/sessions/{id}/rounds/{number}/open` with `{}` | Call `open_round(number)`. Return `kind: "round"` with the four open-round fields, or `kind: "receipt"` with a settled result. |
| Answer | `POST /api/sessions/{id}/answers` with exactly `turn_id` and `answer` | Pass the JSON object unchanged to `submit(payload)`. Return `kind: "receipt"` and the receipt fields. |

Use `dataclasses.asdict` on the returned object, serialize the deadline with
`isoformat()`, and attach the response discriminator. Example responses:

```json
{"kind":"round","round_number":1,"turn_id":"<session-uuid>:v1:1","prompt":"Name a programming language.","deadline":"2026-12-15T22:00:30+00:00"}
```

```json
{"kind":"receipt","turn_id":"<session-uuid>:v1:1","points":60,"total_score":60,"outcome":"playing"}
```

Authenticate before constructing the engine. Return 401 for a signed-out
request, 404 for its missing/foreign session (`LookupError`), and 409 for
`RoundConflict` (future, unopened or unexpected turn). Catch that subclass
before mapping other `ValueError` to 400. Reject query overrides, extra
fields and malformed JSON. Use private, no-store responses. Catch unresolved
`SessionConflict` before `ValueError` too. It signals a storage conflict
that the engine could not reconcile. Return a retryable server error for
storage failures and avoid reporting an unconfirmed award.
Keep the existing session creation/read, leaderboard and history routes intact.
Register gameplay handlers on their own authenticated blueprint. The existing
sessions blueprint rejects nonempty JSON objects in its request hook.

## Frontend sequence

1. Create a session. When ready to show the first prompt, open round 1.
   Start later rounds after the previous descent animation finishes.
2. Display the prompt and count down to its server deadline. Rounds 1–2
   allow 30 seconds, 3–5 allow 25, and 6–7 allow 20. Refreshing the current
   round reuses its deadline. Opening help leaves the deadline running.
3. Submit text and the issued turn ID. A blank or non-text answer before
   expiry leaves the turn open. For nonblank text, the engine case-folds,
   trims and collapses whitespace, then matches the whole text against a
   curated list. It preserves punctuation. Each recognized group earns its
   assigned 10, 15, 30, 60, 85 or 100 points. Unlisted answers earn zero.
4. When the countdown reaches zero, call open again for **that same number**.
   An early check returns the original round. At or after the deadline, the
   server settles zero. Submit also checks expiry. An idle tab needs no
   background job; a returning player resolves the turn on the next request.
5. Process each receipt ID once when calling `showAward(points)`, including a
   zero-point turn. After a lost response retry the same operation. An old
   receipt always reports the total **at that turn**. On reload, reconstruct
   progress from the existing session state before animating new results.
6. After round seven show `won` for a total of at least 500, otherwise
   `lost`. Both finish the session. Depth remains 10 meters per point;
   seven 100-point answers reach 7,000 meters.

## Retries and deployment checks

The server chooses the question, time and award. Atomic `record_points`
selects a single winner when requests race on a turn; all successful retries
return its receipt even if they contain a different answer. A failed reply
after recording turn seven can leave completion pending. Replaying that
turn's open/submit call retries `complete_session` without another award.
Plain session reads do not invoke the engine's recovery path.

Before connecting real players, verify two host workers opening one round
return one deadline, a restart preserves it, and concurrent answer/timeout
requests increment MongoDB counters exactly once. Interrupt finalization,
retry, and verify both wins and losses appear once in completed-game history.
Use acknowledged writes and primary reads for read-after-write consistency.
