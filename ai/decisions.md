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
