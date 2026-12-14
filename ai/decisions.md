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