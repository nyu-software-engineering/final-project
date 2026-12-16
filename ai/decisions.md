# Decision log

## 2026-12-14 — Codex permissions and recording

Supervisor: `berrizy`

- Use the workspace-based `course` permission profile. Keep instructor automations, hooks, agent configuration and the event logger read-only. Deny access to environment files, private key files and `credentials.json` to reduce the risk of recording secrets.
- Require student approval for commits, pushes, pull request actions and dependency changes. Block rebases and force pushes to preserve shared history. Work on feature branches and require another teammate's review before merging.
- Keep the instructor's transcript hooks unchanged. After restart, the automatic Stop event recorded this session under `ai/transcripts/berrizy/codex/`. Refresh the current transcript and check the proposed files for secrets before committing.
- Keep the unfinished frontend out of this configuration commit. Include only the agent configuration, this decision log and the supervisor's five transcript snapshots with their metadata.

### Alternatives considered

- Using only written agent instructions: We chose to add technical permission restrictions as well because written instructions alone cannot guarantee security.
- Using unrestricted agent permissions: We chose restricted workspace permissions to protect sensitive files and instructor automations.
- Including the frontend in the same pull request: We chose to keep the security configuration separate so teammates could review and use it before the frontend was finished.

**Retrospective · Supervision and workflow.** `berrizy` approved the minimum
permissions after asking Codex to propose them first. The problem was keeping
the instructor’s recording active while limiting access to sensitive files.
Codex checked recording after restart. `berrizy` kept the configuration review
separate from unfinished frontend work and supplied the alternatives above.
[Approval](transcripts/berrizy/codex/01a275e1-e9ca-7531-9d0a-21a0de96a5fa--feature-hardware-prototype.jsonl#L193-L203) · [Recording check request](transcripts/berrizy/codex/01a275fb-e8a0-7781-bb49-e6f0571181d6--feature-hardware-prototype.jsonl#L12) · [Alternatives](transcripts/berrizy/codex/01a27607-df94-7882-8773-a50332ce4ff3--feature-hardware-prototype.jsonl#L12)

**Retrospective · Codex.** `berrizy` supervised Codex for the visual frontend.
Codex proposed a plan before coding. `berrizy` tested the browser preview
in stages and directed changes before moving on to the other layers.
[Planning](transcripts/berrizy/codex/01a275e1-e9ca-7531-9d0a-21a0de96a5fa--feature-hardware-prototype.jsonl#L91-L101) · [First preview](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L12-L89)
I chose Codex because I wanted to work directly in VS Code and review and test the changes myself as I went. It also supports the professor's transcript recording requirements.

## 2026-12-14 — Hardware preview

Supervisor `berrizy` requested a browser preview before work on the other layers.
Reuse the Flask route, SVG board and terminal template. Keep depth at 0 m
and use CSS for motion so the preview remains independent of questions and
scoring. Show a steady cursor when the browser requests reduced motion.

**Retrospective · Flask and browser code.** `berrizy` requested Flask,
HTML, CSS and limited JavaScript to keep the project Python-first and avoid
unnecessary dependencies. Codex used Flask to render the initial page,
SVG for lightweight graphics and CSS for the idle animation. The early plan
put depth calculations in Python. In the standalone preview, JavaScript
converts supplied points to meters and updates the counter and scenery
together. The scoring system remains a teammate’s responsibility.
[Technology plan](transcripts/berrizy/codex/01a275e1-e9ca-7531-9d0a-21a0de96a5fa--feature-hardware-prototype.jsonl#L91-L101) · [Implementation](transcripts/berrizy/codex/01a275e1-e9ca-7531-9d0a-21a0de96a5fa--feature-hardware-prototype.jsonl#L171) · [Points preview](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L181-L212)
I chose Flask because it is lightweight and allows me to use Python while using HTML, CSS and JavaScript for the game visuals and animations. I wanted to keep the setup simple.

**Retrospective · Character and setting.** `berrizy` chose a retro computer
system over an underwater setting to fit the CS theme. Codex suggested a
programmer or robot. `berrizy` chose a blinking `>_` cursor and later asked
for half the original size and a softer glow so the computer would feel huge.
[Design discussion](transcripts/berrizy/codex/01a275e1-e9ca-7531-9d0a-21a0de96a5fa--feature-hardware-prototype.jsonl#L108-L138) · [Size feedback](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L89)

## 2026-12-14 — Descent preview

Use one animation clock for board travel and depth. The temporary button
supplies 50 meters per click to descend(meters). Ignore overlapping calls
and apply the destination immediately for reduced motion. Keep the preview
independent of scoring and questions.

**Retrospective.** `berrizy` wanted to test falling before connecting
questions or scoring. The static preview became a moving scene with a
temporary button. Codex kept the cursor near the middle and scrolled the
board upward so the player could follow the character and depth together.
After testing, `berrizy` removed the three arrows because they distracted
from the cursor. [Descent and feedback](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L111-L159)

## 2026-12-14 — Points and Memory

Use newly earned points as input, leaving score calculation to the scoring
subsystem. Preview defaults are 5 meters per point and a fade from 60 to
100 meters. Tie blending to depth so a pause midway preserves the mix.

**Retrospective.** `berrizy` replaced fixed 50 m steps because higher awards
should take players farther. Codex used 5 m per point as a temporary setting.
`berrizy` chose a gradual fade into blue binary digits and memory blocks
over an abrupt background swap to keep the descent continuous.
[Points and Memory](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L181-L212)

## 2026-12-14 — Four-layer progression

Use 10 meters per earned point and cap cumulative depth at 7,000 m.
Assume 0–100 whole points per simulated question for seven preview turns.
Keep that input limit separate from the engine adapter. Fade over the last
200 m before each boundary and reduce visual travel to 1.2 pixels per meter
to keep a 100-point descent readable. Reloading resets the preview.

**Retrospective.** `berrizy` replaced the 5 m trial scale with 10 m per
point so seven 100-point turns could reach 7,000 m. Hardware starts at 0 m,
Memory at 1,000 m, Network at 3,000 m and Computer Core at 5,000 m.
Codex kept thresholds adjustable while the teammate developed the engine.
[Progression request and preview](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L216-L261)

## 2026-12-14 — Depth markers

Anchor signs to the same travel distance as the backgrounds. Allow 2.2
additional seconds per crossed sign near the cursor. Reduced motion steps
between signs. Anchor the terminal sign and floor to the configured depth cap.

**Retrospective.** `berrizy` chose nine scrolling signs over pop-ups so
landmarks would feel part of the computer. The last sign stays at the floor
to show the player reached the bottom. Codex initially added reading time
for closely spaced signs. The continuous descent entry below records why
that timing changed. [Landmark request](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L265) · [Playtest](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L345)

## 2026-12-14 — Answer feedback

Display the supplied award for 1.5 seconds before movement. Match category
labels by exact point value and show points alone for custom preview values.
Zero uses one preview turn without descent. Keep answer evaluation external.

**Retrospective.** `berrizy` replaced the reference game’s categories with
seven CS-themed awards, from 404 Not Found to Root Access Granted. The goal
was to show the value of an answer without distracting from the character.
Codex used a small colored label and stronger accents for rarer awards.
A teammate handles validation and scoring. [Award design](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L312-L341)

## 2026-12-14 — Continuous descent

Use one smoothstep curve per award. Average speed scales with the square
root of points, capped at 125 m/s for readability. Scale sign travel on
short screens instead of changing player speed near signs. Keep the existing
stepped presentation for reduced motion. Root Access gets a brief gold glow
and one extra gold particle per emission.

**Retrospective.** `berrizy` found that slowing down at every sign made
the motion feel choppy. Codex changed to one acceleration and deceleration
per descent and moved the signs more slowly so they stayed readable.
`berrizy` also requested a brief gold effect to reward the top answer.
[Movement feedback](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L345-L381)

## 2026-12-14 — Faster high-point descents

Increase full-award average speed from 125 to 200 m/s, with smaller boosts
at low scores. Slow the signs relative to the scenery to retain two seconds
of central reading time while keeping their crossing depths unchanged.

**Retrospective.** After trying the smoother version, `berrizy` wanted
100 points to feel like rushing through the computer. Codex shortened the
1,000 m trip from eight seconds to five, keeping the same distance and
checking sign reading time. [Speed comparison](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L385-L405)

## 2026-12-14 — Root Access color

Keep the gold cursor and both particles per emission gold until landing.
Use the existing transition back to green and particle fade.

**Retrospective.** `berrizy` wanted the top award to remain visible
throughout the trip. Codex replaced the brief flash and mixed trail with
a gold cursor and an all-gold trail until landing. The next entry replaces
the landing reset. [Full-descent effect](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L409-L427)

## 2026-12-14 — Persistent gold cursor

Root Access now keeps the cursor gold for the lifetime of the game scene,
including reduced motion. Reloading starts a fresh green scene. The extra
gold particles remain specific to a 100-point descent.

**Retrospective.** `berrizy` clarified that a lower score on a later turn
should preserve the earlier reward. Codex tied the cursor color to the game
scene instead of resetting it on landing. Only the particle bonus ends with
the descent. [Correction](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L431-L449)

## 2026-12-14 — Motion preferences and preview boundaries

Restart the remaining movement from the current depth when the motion
preference changes. Count a turn once across the preview and direct entry
points. Keep shared pytest configuration untouched and run pytest frontend.

**Retrospective.** Codex reproduced a jump from 381 m back to 256 m when
reduced motion was enabled. `berrizy` requested a fix. Codex restarted the
remaining trip at the current depth instead of replaying earlier signs.
A separate test showed that direct calls bypassed the button’s turn limit,
so Codex applied the same limit across entry points.
[Review](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L453-L482) · [Regression tests](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L489-L515)

**Retrospective · Testing and discovery.** `berrizy` requested a coverage
review and tests for missed cases. Flask tests alone covered only the server.
Codex used pytest for the page and assets and Node tests for movement,
awards and game state. To avoid affecting teammates, Codex ran
`python -m pytest frontend` and left the shared `testpaths` change for team
discussion. The run recorded 19 passes and 100% line coverage for
`app.py` and `descent.js`. Black and Pylint passed. The real input test
was skipped because Chrome could not open a blank page. The simulated
controls do not verify browser rendering.
[Discovery options](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L492) · [Results](transcripts/berrizy/codex/01a2760b-0d01-7213-b152-4499efebb2df--feature-hardware-prototype.jsonl#L570)

## 2026-12-14 — Frontend tests before commit

`berrizy` requested removal of the automated Chrome test before committing.
The previous suite kept it as an optional check, but Chrome could not open
a blank page and the check skipped. Keep the Flask and Node tests and use
manual browser testing for visual behavior.

## 2026-12-14 — Adoption of the merged Digital Descent frontend

**Supervisor** `nonyembaezue`

After reviewing and merging the game-visuals pull request, `nonyembaezue`
adopted the Digital Descent frontend developed under `berrizy`'s supervision
as the foundation for CS Krillion. The supervisor discarded the earlier
uncommitted Flask foundation and fast-forwarded `frontend-setup` to the
merged main branch. This decision supersedes the ocean-themed proposal.

**Alternatives and rationale**

Continuing the separate Flask application would duplicate functionality
and increase integration and maintenance work. Redesigning the merged
frontend around the ocean theme would replace the team's existing visual
work. Extending Digital Descent preserves Flask rendering, four visual
layers, animated descent, award feedback, progress tracking, accessibility
features and automated tests. Future work can focus on trivia interaction,
backend integration, game completion, testing and deployment.

The backend remains responsible for scoring, answer validation and
authoritative game state. The team still needs to confirm the preview
scoring values before integration. Preserve the existing transcripts as
the record of the earlier approach and the supervisor's change of direction.

## 2026-12-14 — Development question panel

Supervisor `nonyembaezue` approved the question display and free-text input
together. A Jinja include and separate stylesheet place the sample below
the scene so long prompts can wrap without covering the cursor or awards.
Replacing the points controls now would remove the working descent preview.
Keep those controls and their counter independent of the sample question.

A small script handles native form submission for both Enter and button
activation, cancels navigation and announces local feedback. It leaves the
typed text in place for editing. The sample stays on question one while the
team confirms how real prompts, answers and game state will be exchanged.

## 2026-12-14 — Chrome review of the question interface

Supervisor `nonyembaezue` manually reviewed the question interface in Chrome
and confirmed that the layout, question display, answer input, focus
indicators and local submission feedback worked correctly. The panel matched
the existing Digital Descent visual design. Based on that review, the
supervisor approved the current presentation without further visual changes.

## 2026-12-14 — System Access visual preview

Supervisor `nonyembaezue` approved a separate GET `/login` page with
provisional CS Krillion and Digital Descent branding. A standalone template
keeps the gameplay controls and scripts off the entrance screen and leaves
`/` available for the existing preview. Reusing the Hardware stylesheet,
board artwork and reduced-motion rule avoids maintaining duplicate visuals.
Styles specific to the centered panel are scoped to the login page.

While the team confirms authentication requirements, a native HTML
disclosure explains the placeholder. Keyboard users can open it without
JavaScript. The page has no credential fields, session handling or
authentication requests.

## 2026-12-14 — Chrome review of System Access

Supervisor `nonyembaezue` opened the login page in Chrome and approved the
visual design. The Hardware background, centered panel, terminal cursor,
branding and typography rendered correctly. This review covered presentation.
Authentication and trivia backend integration remain pending team specifications.

## 2026-12-14 — Frontend supervision and verification

`nonyembaezue` used Codex with the course recording hooks to keep the
implementation and review history together. The supervisor split the original
broad setup plan into separately approved tasks and reviewed both interfaces
in Chrome. Flask and Node tests check rendering and simulated interactions.
Browser review complements those tests by checking layout and appearance.
The frontend suite passed all 9 Python and 17 JavaScript tests during PR
preparation. The sample question and login placeholder remain independent
of backend services so the team can review them before agreeing on contracts.

## 2026-12-14 — Formal frontend verification before review

Supervisor `nonyembaezue` installed pytest-cov, Black and Pylint in the
existing isolated `.venv` from the VS Code terminal after package downloads
failed in the agent environment. This kept development tools out of the
frontend runtime requirements. The supervisor fetched origin and the local
comparison showed no commits ahead or behind `origin/main`.

All 9 Python tests passed. pytest-cov measured 100% statement coverage of
`frontend/app.py` (8 of 8), exceeding the 80% minimum. All 17 Node tests
passed. Node reported 100% line, branch and function coverage for both
`descent.js` and `question.js`.

Black's parallel diff check could not open a local socket. Running
`black --check --workers 1 frontend` passed for all four Python files.
Pylint initially reported E0401 for the three test modules (8.30/10).
Running from the repository root with `PYTHONPATH="$PWD"` matched pytest's
import path and yielded 10.00/10 without suppressing diagnostics or changing
application code. Authentication and trivia backend integration remain pending.

## 2026-12-14 — Game session model

Sally Hegab (`sallyhegab`) directed Codex to start PR 1 with standalone
session logic. MongoDB persistence follows in PR 1. Leaderboard and player
history with statistics are separate PRs 2 and 3.

Use a UUID per game and UTC timestamps. Each engine turn needs a stable
ID within its game so retries can be rejected even when questions recur.
Derive total score and completed turns from immutable turn records. Accept
integer awards and leave scoring and completion decisions to the engine.
A lock protects updates to one in-memory instance. Persistence will need
atomic checks across processes.

Seven unit tests passed. Python 3.10 trace reported 100% line coverage for
backend.game_sessions. Black passed and Pylint scored 10.00/10.

## 2026-12-14 — MongoDB session repository

Sally Hegab asked Codex to isolate persistence behind an injected MongoDB
collection. Insert fresh games with the session UUID as _id. Append each
validated Turn and increment counters in one conditional update. Require an
active game and an unused turn ID. Completion uses the server clock and
only matches active games. A failed match raises SessionConflict without
retrying or inserting. These checks apply to writes through the repository.

The backend uses standard-library mocks for now. PyMongo 4.10.1 is available
locally under Python 3.10. No dependency files changed. All 15 backend tests
passed with 100% trace line coverage for both modules. Black passed and
Pylint scored 10.00/10. Live MongoDB integration remains untested.

## 2026-12-14 — Player session endpoints

Sally Hegab directed Codex to add game creation and state retrieval only.
A Flask Blueprint accepts a repository and a trusted identity callback that
runs on each request. The host app must register it when auth is available.
POST /api/sessions accepts an empty body or an empty JSON object. GET
/api/sessions/<session_id> scopes MongoDB reads to the authenticated player
and returns the same 404 for missing and foreign games. Award and completion
writes remain internal to the engine. The frontend preview is unchanged.

All 21 backend tests passed using Python 3.10, a mock collection and a
test identity provider. Trace reported 100% line coverage across the three
session modules. Black passed and Pylint scored 10.00/10.

## 2026-12-14 — Session dependencies and verification

Sally Hegab requested backend setup and integration documentation. The
backend requirements match the frontend Flask range and use PyMongo 4.x
starting at 4.10. The guide uses standard-library unittest and trace.

Sally independently reported 21 passing tests with 100% coverage and eight
passing checks against a separate MongoDB container covering creation,
awards, duplicate turns, concurrent submissions, ownership, completion
and counters. Codex reran the 21 automated tests with 100% line coverage
and verified the documented Blueprint registration with a mock collection.

## 2026-12-14 — One session update path

Sally Hegab approved removing GameSession to avoid competing in-memory
and database updates. create_session now returns an immutable SessionState
directly. The repository owns awards and completion. Codex verified creation
and retrieval with a mock collection. Sally deferred test migration.

## 2026-12-14 — Leaderboard

Sally Hegab requested rankings from existing sessions. Reuse the authenticated
sessions blueprint and read only user IDs and stored scores for games with
both completion markers. Keep the maximum per player in memory. Ties share
a rank (1, 1, 3) and sort by user ID. This avoids a second stored scoreboard.

## 2026-12-14 — Leaderboard page

Reuse the Hardware circuit background and terminal colors. Fetch the
authenticated session rankings on the same origin. Render player IDs as
text and preserve server ranks. Distinguish signed-out, empty and failed
requests without inventing scores or a preview identity.

Sally approved the game template and Flask route edits. Link the game
header to /leaderboard and return to /. The standalone preview has no
session blueprint, so explain a missing API without simulating scores.

## 2026-12-14 — Player game history

Use the authenticated session owner to filter completed games in MongoDB.
Return every recorded final score and UTC completion time with its session ID.
Sort newest first and use the session ID to break ties. Reuse session totals
so history needs no separate storage or turn data.

## 2026-12-15 — Personal game statistics

Reuse the game history filter and read only final scores from the sessions
collection. Count and sum every completed game, including repeat scores.
Use the first score as the initial high so negative scores work. Return
zeros for an empty history and leave average rounding to the client.

## Player stats page

Link /player-stats from the leaderboard and reuse its styles. Read the
signed-in player's summary and newest-first history from the sessions API.
Show local completion times and round displayed averages to two decimal
places at most. Keep missing preview APIs distinct from an empty history.

After supervisor review of scope, defer API integration until design
approval. Use labeled sample data and highlight the highest score.

## Approved player stats integration

Fetch both authenticated session endpoints on the same origin, as on the
leaderboard. Keep the approved date format, highlight tied best scores,
and show exactly two decimal places for averages. Leave identity and
repository injection to the backend host.

## Game navigation

Group Leaderboard and Player Stats in the game header using the existing
link style. Move the pair below the layer and depth on narrow screens.

## 2026-12-15 — How to Play (berrizy)

**Problem and decision.** Players needed the rules without losing progress.
berrizy chose a native dialog beside Leaderboard and Player Stats, with separate
help styles and controls. The final layer is called Computer Core.

**Alternative considered.** The original copy called the last layer Core.

**Reason.** Computer Core matches the in-game label. The dialog keeps the
game and typed answer in place while players read the rules.

## 2026-12-15 — Faster descent (berrizy)

**Problem and decision.** Descent felt slow in the Chrome playtest. berrizy chose
a 50% increase across scores, raising the full-award average to 300 m/s and
shortening the minimum trip to 600 ms.

**Alternative considered.** Keep the 200 m/s full-award average and 900 ms
minimum that berrizy tested first.

**Reason.** A 1,000-meter trip now takes about 3.33 seconds instead of five.
The easing curve, scoring and marker positions stay the same. At full speed,
markers remain in the central 54% of the screen for at least 1⅓ seconds.
Reduced-motion reading intervals stay unchanged.

### 2026-12-15 — Chrome playtest and final review (berrizy)

After testing the popup and faster descent in Chrome, berrizy chose to keep
both as implemented. The automated Chrome run returned no usable result,
so visual approval came from the manual playtest. Keep homepage work separate.

The final checks passed 49 Python tests, 11 subtests, and 26 JavaScript tests.
Black passed. Pylint scored the new Python test 10/10 and the full set 9.97/10
with two duplicate-code warnings in unchanged tests.

## 2026-12-15 — CRT homepage (berrizy)

**Problem and decision.** berrizy wanted players to feel like they were entering
the computer. berrizy chose a short CRT boot sequence with the existing cursor,
followed by a zoom into Hardware on the same page. CSS handles the movement.
Question logic loads after landing. Reduced motion skips the sequence.

**Alternatives considered.** The options included a plain title screen and a
separate landing page that would navigate to the game.

**Reason.** The monitor gives the cursor a setting, and keeping the scene
on one page allows a continuous transition. The intro leaves the player
at zero meters without awarding points or using a question.

## 2026-12-15 — In-game navigation (berrizy)

**Problem and decision.** berrizy wanted the game screen to feel less crowded.
berrizy moved Leaderboard and Player Stats to the homepage and kept the full
How to Play label there. During play, a boxed question mark opens the same
dialog beside Back to Homepage. Leaving an active game requires confirmation.

**Alternatives considered.** The first design kept all three controls in
the game header. berrizy also tested a smaller text-only How to Play button.

**Reason.** The question mark takes less space while keeping help available.
Confirmation protects progress through the final award and descent.
berrizy tested the homepage and gameplay changes in Chrome and approved the design.

## 2026-12-15 — Digital Descent game engine (mosada2515)

After reviewing Codex's plan, mosada2515 approved a Python engine within
the existing backend. Reuse session turn records and the frontend's award
values. Keep rendering, authenticated routes and MongoDB persistence with
their owners. A separate service would add deployment work and a second
score store could disagree with the leaderboard.

Use seven playable CS prompts with curated rarity tiers and explicit aliases.
Each settled round earns 0, 10, 15, 30, 60, 85 or 100 points. Decide the
outcome after seven rounds, with 500 points reaching Computer Core.
Fixed tiers keep scores comparable across games without a live popularity
dataset. The supervisor replaced the proposed flat 30-second timer with
30 seconds for rounds 1–2, 25 for 3–5 and 20 for 6–7, and chose playable
content over the proposed fixture catalog.

Bind the deadline and score to a server-issued turn. A stable turn ID and
the existing repository's conditional write let retries share one result.
The engine contract specifies a durable deadline adapter so a refresh or
second worker cannot reset the timer. Test with an injected clock and store.
[Supervision transcript](transcripts/mosada2515/codex/01a27b9b-671b-7b22-b76e-11d1b990ecdd--feature-game-engine.jsonl)

Codex verified 14 engine tests on Python 3.10 and 50 backend tests including
the engine on Python 3.12. Standard-library trace reported 100% line
coverage for the engine and each backend module. Black passed and Pylint
scored the new Python files 10.00/10. Package downloads were unavailable;
the full suite used local Flask 3.0.3. Testing used a simulated ledger and
clock. Live MongoDB, browser integration and supervisor playtesting remain
pending.

During mosada2515's requested pre-commit review, Codex reproduced an expired
round being returned as playable when deadline storage was slow. Checking the
clock after the read fixed the regression. The integration contract also
calls for a separate gameplay blueprint because the existing session request
hook rejects answer payloads.

An isolated Python 3.13 environment installed Flask 3.1.3 and PyMongo 4.19.0
from cached wheels using the unchanged backend requirements. All 51 backend
tests passed there; coverage.py counted 289 statements and 74 branches, all
covered. All 15 engine tests also passed on Python 3.10. Black passed and
Pylint scored the engine and its tests 10.00/10.

## 2026-12-15 — Dynamic question panel with local fixtures

Supervisor `nonyembaezue` approved installing the declared backend requirements
in the isolated environment and preparing the interface before gameplay HTTP
handlers are available. Cached wheels supplied PyMongo and dnspython. The
baseline passed 73 Python tests, 104 subtests and 31 Node tests.

The existing homepage loads the panel after the entrance animation. Two
labeled samples exercise the engine's OpenRound and Receipt fields without
copying answer keys or predicting API routes. The panel submits only the
issued turn ID and text to a local fixture. It displays the receipt total
directly. Manual sample navigation keeps the descent preview independent.
The timer uses an absolute deadline. Expiry locks input and offers a local
replay without assigning points. Live timeout resolution and progression
will require the backend and coordination with the animation owner.

After implementation, 73 Python tests, 104 subtests and 35 Node tests
passed. Python statement coverage was 100% across the frontend app and
backend. Node reported 100% line coverage for question.js and 97.78%
branch coverage. Node omitted leaderboard.js from the coverage report.
Frontend Black and Pylint passed. A separate check passed serialized
Python OpenRound and Receipt values through the JavaScript panel.

## 2026-12-15 — Persistent turn deadlines

Supervisor `nonyembaezue` approved a MongoDeadlineStore implementing the
existing DeadlineStore protocol with a separate `turn_deadlines` collection.
An in-memory timer would lose deadlines across workers and restarts. Using
the engine-issued turn ID as MongoDB's unique document ID and an atomic
`$setOnInsert` preserves the first deadline without changing session documents.
The adapter returns the stored UTC timestamp at BSON millisecond precision.
On duplicate key it reads the winner from the primary. Missing winners and
storage failures propagate so the engine cannot grant an unconfirmed extension.

Nine unit tests passed, including an eight-worker simulation, real BSON
conversion and reopening through a fresh PlayerGame and store. The regression
run passed 82 Python tests, 104 subtests and 35 Node tests. Python coverage
was 100% including branches. Black passed on 24 files. Pylint scored the two
new files 10/10 and the full project 9.98/10 due to two existing R0801
findings in the leaderboard and player statistics tests.

The opt-in live test uses a unique local database, races eight workers and
checks a fresh client before cleanup. Local socket and Docker access were
blocked, so live MongoDB concurrency and persistence remain unverified.
With local MongoDB running, use
`RUN_DEADLINE_MONGO=1 .venv/bin/python -m pytest tests/test_deadline_store.py`.

## 2026-12-15 — Human verification of MongoDB deadlines

Supervisor `nonyembaezue` ran the command above independently in the VS Code
terminal against local MongoDB on port 27017. All 10 tests passed in 0.18s,
including the isolated eight-worker race and read through a new client.
This resolves the live verification limitation recorded above.

## 2026-12-15 — Authenticated gameplay HTTP blueprint

Supervisor `nonyembaezue` approved round opening and answer submission under
`/api/sessions`. The existing session blueprint rejects nonempty JSON
objects, so a separate gameplay blueprint accepts the engine's payloads.
It requires an injected identity callback on every request. PlayerGame
uses the authenticated owner and shared stores for access checks, deadlines,
scoring, replay and completion. Only the tests supply simulated identities.
Production registration remains a separate task.

The handlers serialize rounds and receipts, mark responses private and
non-cacheable, and return the same 404 for foreign and missing sessions.
An unresolved storage conflict or unconfirmed write returns 503 so callers
can retry the same turn without assuming an award.

All nine new HTTP tests passed with the real engine, SessionRepository and
MongoDeadlineStore over mock collections. Regression results were 91 Python
tests and 104 subtests passed, 35 Node tests passed, and 100% Python statement
and branch coverage. The optional live test was skipped by default. A separate
agent rerun failed at the localhost permission check before database access.
The supervisor's successful live run above remains the database evidence.
Black passed on 26 files. Pylint scored the new files 10/10 and the project
9.99/10 with two pre-existing duplicate-code findings in the leaderboard
and player statistics tests. Docker and deployment remain teammate-owned.

## 2026-12-15 — Backend application factory and registration

Supervisor `nonyembaezue` approved assembling both blueprints in a backend
Flask factory. Each factory call requires a trusted identity callback before
opening MongoDB. Both blueprints use that same callback on every request
and share one SessionRepository. MongoDeadlineStore uses the turn_deadlines
collection from the same database. Production authentication remains pending.

The factory reuses db.connect and db.sessions_collection so the existing
connection settings and indexes apply. Creating the app once per worker
keeps the client pool across requests. A factory-owned client closes on
startup failure, app disposal or normal process exit. A caller injecting
a database retains responsibility for closing its client.

Five factory tests checked registration, signed-out access to all seven
endpoints, a turn across both blueprints and client lifetime using test
identities and mock collections. The full default suite passed 96 Python
tests, 111 subtests and 35 Node tests. The opt-in live deadline test was
skipped. Python statement and branch coverage reached 100%. Black passed
on 28 files. Pylint scored the new files 10/10 and the project 9.99/10
with the two existing duplicate-code findings in the ranking and stats tests.

## 2026-12-15 — Seven-round HTTP verification

Supervisor `nonyembaezue` approved testing the registered backend through
Flask's HTTP test client. One scenario runs against collection doubles and
an opt-in, uniquely named local database. It uses generated test identities,
reopens rounds, expires round six, retries each turn with a changed answer,
and verifies seven recorded turns, a 600-point win, history, statistics,
rankings and private access. The live variant waits for the real deadline
and removes its database after testing.

The simulated run passed. Localhost access failed at the live MongoDB ping
before database creation. The earlier human deadline-store check did not
exercise this game. Run the new check from a terminal with MongoDB access:

```sh
RUN_GAME_MONGO=1 .venv/bin/python -m pytest tests/test_game_integration.py -v
```

Default regression results were 97 Python tests and 111 subtests passed,
two opt-in MongoDB tests skipped, and 35 Node tests passed. Python statement
and branch coverage was 100%. Black passed on 29 files. Pylint scored the
new test 10/10 and the project 9.99/10 with two existing R0801 findings.

### Authentication configuration proposal awaiting approval

Keep the System Access page on the frontend and verify identity in the
backend through the shared current_user_id callback. Prefer revocable
server-side sessions over browser-held identity claims. No provider was
found in this checkout. Authentication is still unimplemented.

The deployment owner would route /api/* to the backend and page requests
to the frontend on one HTTPS origin. Preserve cookies, Set-Cookie, Origin
and X-CSRF-Token, and disable caching of private responses. Configure
PUBLIC_ORIGIN and MONGO_DB_NAME. Supply MONGO_URI and a high-entropy
AUTH_SESSION_KEY through backend-only runtime environment variables.
Humans configure production secrets. No secret values belong in the
frontend, images, logs or repository. Proposed limits are 30 minutes idle
and eight hours absolute. No deployment or networking files changed.

## 2026-12-15 — Account and session authentication

Supervisor `nonyembaezue` approved Tasks 5A–5F together. The backend now
uses the declared argon2-cffi dependency for Argon2id password hashes.
The users collection uses unique lowercase public handles as document IDs
to match the existing leaderboard. Registration reserves handles already
attached to game records so a new account cannot inherit another player's
history. The login form explains that handles are public.

The existing identity callback reads a verified MongoDB session. Revocable
server records support logout across workers and enforce 30 minutes idle
and eight hours absolute independently of TTL cleanup. Session identifiers
rotate after registration or login. A keyed digest binds CSRF protection
to the current cookie, including before login. All writes require the
configured origin and CSRF header. Login and registration share throttling.
Only explicit local development permits HTTP on loopback. The Hardware
page uses same-origin requests and Start Descent rechecks sign-in before
the existing animation. Gameplay fixtures remain independent of auth.

See [authentication configuration](../backend/AUTHENTICATION.md) for the
database, secret provisioning, local launcher and deployment handoff.
The deployment owner retains Docker and networking configuration.

PyPI DNS failed in the agent environment, so real Argon2id and live
MongoDB authentication verification are pending. The production factory
fails closed without the package. The tests used an isolated password
double and simulated MongoDB collections to check registration, login,
logout, expiration, CSRF, gameplay and owner separation. No credential
or session values were included in the report.

Regression checks passed 107 Python and 40 JavaScript tests plus 111 Python
subtests. Four checks skipped (Argon2id and three live MongoDB tests).
Coverage with branches reached 99% for backend Python and 100% for the
frontend Flask app. Node reported 100% lines and 96.63% branches on the
instrumented scripts, excluding leaderboard.js. Black passed on 33 files.
Pylint scored the authentication changes 10/10 and all Python files 9.99/10
with the two existing R0801 findings.

### 2026-12-15 — Authenticated Digital Descent gameplay

Approved by nonyembaezue and implemented with Codex on frontend-integration.
The existing login check supplies the in-memory CSRF proof for same-origin
session and gameplay writes. The production page no longer offers sample
questions or manual point controls. The server selects prompts, settles
timeouts and supplies all awards and outcomes. Reopening the same round
after expiry or an uncertain answer response avoids a second submission.

The existing award animation signals completion before the next round opens.
Saved turns restore depth and gold directly. Only the game ID goes into the
current browser history entry so reloads recover server progress without
storing credentials or duplicating score logic. Returning home via the game
button clears that entry. Final results link to the existing rankings and
player statistics. Docker, deployment and networking remain teammate-owned.

The authenticated Flask test completed seven rounds with 610 points and
verified history, stats, leaderboard and cross-player denial. A separate
seven-round test included expiry and duplicate submissions. Both used
collection doubles. Python passed 108 tests and 111 subtests. Three live
MongoDB tests were skipped because loopback access was denied. Backend
coverage was 99% and Flask frontend coverage 100% including branches.
All 41 Node tests passed with 100% line and 95.45% branch coverage.
Black passed on 33 files. Pylint scored 10/10 on the changed Python tests
and 9.99/10 overall, below the configured 10 due to two existing R0801
reports in leaderboard and player stats tests. Chrome and live database
verification remain pending. See backend/AUTHENTICATION.md for local steps.

### 2026-12-15 — Human verification before submission

@nonyembaezue independently ran the live MongoDB regression tests and
manually verified the application in Chrome. The supervisor reported that
all checks passed, including registration, login, logout, seven-round
gameplay, scoring, descent animation, question expiration, refresh recovery,
final results, the leaderboard and player statistics. This resolves the
pending live database and browser checks recorded above.

## 2026-12-15 — MongoDB connection setup

Supervisor `Leslie-Sampaney` directed Claude Code (Opus 5.5) to add the
database setup the session repository was missing. A new `backend/db.py`
reads `MONGO_URI` and `MONGO_DB_NAME`, defaulting to a local database, and
builds one client per process with timezone-aware datetimes, majority write
acknowledgement and a five-second server timeout. It creates a `user_id`
index for owner-scoped reads and a compound index for the leaderboard filter
and sort, then returns the `sessions` collection to inject into
`SessionRepository`. `env.example` holds dummy values only. A root
`docker-compose.yml` runs `mongo:7` on a named volume, bound to localhost
because the development instance has no authentication. Existing backend
and frontend files are unchanged. Registering the blueprint in the host app
waits for team agreement and authentication.

**Alternatives.** A managed database (DigitalOcean Managed MongoDB or Atlas)
is preferred for production over a container on a droplet. The URI goes in a
GitHub Actions secret entered by a human. mongomock was not added, to avoid a
new dependency. Standard-library mocks cover the connection boundary.

**Verification.** Claude ran 34 backend tests, which passed under Python 3.15
in a fresh `.venv`. Trace reported 100% line coverage for `backend.db`.
Black passed and Pylint scored 10.00/10. Docker was not running, so the
compose file and a live connection remain untested.

## 2026-12-15 — Backend as a separate service

Supervisor `Leslie-Sampaney` chose to run the backend as its own service
rather than inside the frontend container, so frontend, backend and MongoDB
are three subsystems that can each have a container and pipeline. Claude Code
(Opus 5.5) added `backend/app.py` on `feature/backend-service`, which builds
on `backend/db.py` from `databaseSetUp`. `create_app()` connects through
`backend/db.py`, creates the session indexes, registers the existing sessions
blueprint and adds `GET /health`, which returns 200 when MongoDB answers and
503 when it does not. `python -m backend.app` starts Flask's development
server on `HOST` and `PORT`, defaulting to 127.0.0.1:5001. No existing file
changed and no dependency was added.

Until the authentication subsystem exists, the identity provider treats
every request as signed out, so session routes return 401. It must never read
an identity from request fields or client headers.

**Alternatives.** Loading the blueprint into the frontend's Flask app is
simpler, but leaves the backend without its own process, container or
pipeline. A temporary identity from an environment variable would allow
local demos but risks reaching production, so it was not added.

**Follow-ups for the team.** The frontend JavaScript fetches
`/api/sessions/...` from its own origin, so the frontend must forward those
requests to the backend (or the backend must allow cross-origin requests).
That change belongs to the frontend owner. Production needs a WSGI server
such as gunicorn, which is a new dependency for team approval. Dockerfiles,
compose services and CI follow in later work.

**Verification.** 54 backend tests passed. The trace tool reported 95.1%
for `backend.app`; the misses are a multi-line signature and the `__main__`
guard. Black passed and Pylint scored 10.00/10. A live run against
`mongo:7` in Docker (on host port 27018, because a local MongoDB Windows
service holds 27017) returned 200 from `/health`, 401 from the session routes
and 503 from `/health` after MongoDB was stopped. Both indexes were created.


## 2026-12-15 — Dockerfiles for backend and frontend

Supervisor `Leslie-Sampaney` asked Claude Code (Opus 5.5) for the custom
subsystems' containers and confirmed deployment will be on DigitalOcean.
On `feature/docker`, built from `feature/backend-service`, `backend/Dockerfile`
and `frontend/Dockerfile` use `python:3.13-slim`. They install each
subsystem's own `requirements.txt` before copying code, so dependency layers
are cached, and run as a non-root user. Each `.dockerignore` keeps `.env`
files, caches and the frontend tests out of the images. The backend is copied
as the `backend` package because it uses relative imports. Both containers
listen on `0.0.0.0` at `$PORT`, which DigitalOcean App Platform sets, with
defaults of 5001 for the backend and 5000 for the frontend. Docker health
checks call the backend's `/health` and the frontend's `/`. Images are built
for amd64, which DigitalOcean runs. No existing file changed.

**Alternatives.** Gunicorn is the production server, but it is a new
dependency in two teammates' `requirements.txt` files, so the containers run
Flask's development server until the team approves it. The swap is a
one-line `CMD` change. The backend fails fast if MongoDB is unreachable at
startup instead of retrying in code. The platform or compose restart policy
restarts it.

**Verification.** Both images built: backend 197 MB, frontend 184 MB, amd64,
running as `appuser`, containing only app files. With `PORT=8080` and the
compose MongoDB on a shared Docker network, both containers became healthy.
The backend returned 200 from `/health` and 401 from `POST /api/sessions`.
The frontend returned 200 for `/`, `/login`, `/leaderboard`, `/player-stats`
and a static stylesheet. With MongoDB stopped, `/health` returned 503. A
backend started without MongoDB exited with `ServerSelectionTimeoutError`
after 5 seconds. Test containers, images and the throwaway database were
removed.

**Restoration note.** Merging `main` through GitHub's conflict editor kept
only `main`'s side of this file, so the three entries above were dropped: the
first in PR #7's merge `c4b28a6`, the second in this branch's merge `0dc1b0a`
and the third in `feature/docker`'s merge `772c526`, merged as PR #14. They are
restored unchanged from commits `6555d6e`, `14066f3` and `0280731`. When
resolving conflicts in this file, keep both sides' entries.

## 2026-12-15 — Merge backend service and authenticated gameplay

Under @nonyembaezue’s supervision, Codex combined frontend-integration
(0ea105a) with origin/main (c749591). Both decision histories are preserved.
The authenticated factory retains ownership and cleanup of its MongoDB pool,
shared session and gameplay identity, persistent deadlines and CSRF checks.
Leslie’s session repository extension, MongoDB health check, HOST and PORT
settings and module entry point now use the same factory. Production still
requires valid authentication configuration. The temporary signed-out
provider was superseded by verified server sessions.

All 15 factory tests from both branches passed. The merged suite passed
118 Python tests, 111 subtests and 41 JavaScript tests. Three opt-in live
MongoDB tests were skipped. Coverage reached 99% for backend Python, 100%
for frontend Flask and 100% of JavaScript lines (95.45% branches). Black
passed. Pylint scored 10/10 for both resolved Python files and 9.99/10
overall with the two existing duplicate-code findings in frontend tests.

Compose configuration validated and defines MongoDB only. A module startup
check with mocked MongoDB and Flask listener verified the Dockerfile address,
health response and anonymous session rejection. Docker socket access was
denied, so container startup remains unverified. Deployment still needs
PUBLIC_ORIGIN, AUTH_SESSION_KEY, MongoDB settings and same-origin API routing.
No deployment configuration was changed during resolution.

## 2026-12-15 — Shared droplet deployment plan (sallyhegab)

Sally selected /home/deploy/digital-descent and public HTTP port 8081
without a domain. Codex prepared a separate host Nginx site for review.
Loopback ports 8101 and 8102 are proposed pending Docker owner confirmation.
The demo filters cookies because HobbyHub shares the IP. Real authentication
requires further review. No deployment or HobbyHub changes were made.

## 2026-12-16 — Deployment review (sallyhegab)

Keep the staged HTTP demo offline. The integrated backend requires an exact
HTTPS origin and session cookies, which the demo proxy filters. Preserve
HobbyHub's existing listeners and configuration. No live changes were made.

Sally selected https://45.55.89.36:8081 without DNS. Drafted a separate
Compose project and a game-only cookie filter. Production images, IP TLS,
shared-host cookie safety and live checks remain pending. SSH was blocked
before authentication.

Sally requested the existing Dockerfiles and no added dependencies. The
deployment Compose file now builds both services with their original
commands and loopback ports. Keep access limited to a supervised demo
because the images start Flask development servers. No live changes.

Sally confirmed a teammate owns Docker and CI/CD. Pause the separate SSH
deployment path and defer workflow integration to that owner. The droplet
uses the team's Dockerfiles, a local deployment Compose draft and a
server-only deploy/mongo.yaml. Preserve the existing digital-descent
project and volume during reconciliation. Remote branches were unreachable.

## 2026-12-16 — Manual deployment and pre-PR review (sallyhegab)

Sally deployed the existing images as Compose project `digital-descent`.
This supersedes the HTTP proposal. Nginx serves https://45.55.89.36:8081/
and proxies pages and API calls to loopback ports 8101 and 8102. Only the
game session cookie is forwarded to the API. HobbyHub retains ports 80
and 8080. The sites share Nginx and the IP, so ports alone cannot isolate
cookies. Lego validated the IP on 443. Sally configured twice-daily renewal
checks and a hook to test and gracefully reload Nginx after renewal.

Sally explicitly authorized generating the manual runtime key on the
droplet outside Git. The separate GitHub Actions secret remains available
for the CI/CD owner. Switching keys invalidates active sessions. Preserve
the private MongoDB network, database `digital_descent` and persistent
volume `digital-descent_mongo-data` when integrating the workflow.

Sally reported three healthy containers, backend health OK, HTTPS 200
for the home page and session endpoint, 401 for anonymous stats and 200
for HobbyHub on the droplet. Codex matched both local deployment files
to the supplied terminal output. Base Compose validation passed with
dummy values. Targeted auth and backend app tests passed (26 passed,
one live MongoDB test skipped). No credentials were identified in the
reviewed deployment files, documentation or saved deployment transcripts.

The droplet-only `deploy/mongo.yaml` override is missing from the branch.
Coordinate with the Docker owner before publishing a reproducible setup.
External checks from the review environment could not reach either site.
Public reachability, browser login and gameplay, and the next certificate
renewal remain unverified. The Flask development servers limit this setup
to a demo.

## 2026-12-16 — Subsystem workflows and status badges (nonyembaezue)

Under @nonyembaezue’s supervision, Codex added independent frontend and
backend workflows for pushes and pull requests to main and linked the
badges to Sally’s repository. Each workflow tests Python 3.13 with an 80%
coverage floor and builds from the existing subsystem context. Frontend
also tests JavaScript. Only successful main push runs in the team repository
can enter the production release job. Image names and SSH details are
operator settings. No credentials or deployment paths were inferred.

The shared release script tags by commit, deploys by digest and checks main
before updating. Separate release groups avoid the two services displacing
each other in a shared pending queue. Both take the same remote directory
lock and update only their own service with no dependency restarts. A
stdin image override preserves the base Compose file, droplet-only MongoDB
override and host Nginx configuration. The owner must confirm the existing
host setup and configure the production environment before release.

Local Python 3.15 checks passed 14 frontend tests (100% coverage) and 104
backend tests (98.56%, 111 subtests, three optional MongoDB skips). Node 26
passed 41 tests. Black passed. Pylint reported the two existing duplicate-code
warnings (9.99/10). YAML parsing, shell syntax, Compose image selection with
dummy settings and simulated releases passed. The dry run exposed an invalid
path reaching the SSH stub. Explicit validation now rejects malformed paths
and image names before SSH. Docker socket access was denied. Hosted runner
versions, real image builds, registry uploads and deployment remain unverified.
