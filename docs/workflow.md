# Workflow

How one issue goes from start to merge. There are two flows: the feature flow for the supervisor and their agent, and the review flow for the reviewer and theirs. Both end every agent session with the same hand-in step. Follow the steps in order. Do not skip or reorder them.

- **Supervisor**: the teammate who runs the agent. The supervisor owns the branch and the pull request.
- **Agent**: the AI the supervisor runs. A reviewer who runs their own agent is that agent's supervisor.
- **Reviewer**: a different teammate, never the author.

"Issue" always means a GitHub issue on our repo. Every issue has a number.

One pull request closes one issue, or several when the supervisor asks for several issues in one pull request, and covers only their scope. The review transcripts pull request in R6 closes none. Anything else found on the way becomes a new issue, which the agent tells the supervisor about and the supervisor opens.

## Transcripts

The course's hook saves every running session after each reply and again when the session closes, under the branch checked out at that moment. So the reply that commits the transcripts always leaves a change behind, and a session left open while you switch branches is saved under the new branch. The hand-in step at the end of this page closes the session first and commits after, so nothing is left behind.

- Transcripts from any of your own sessions are never deleted, stashed, moved or skipped. They are committed and pushed, since a transcript that is never pushed earns no credit. One that is not part of the work is committed and left out of the Transcripts links. Transcript files never count against a pull request's scope.
- Run one session at a time in the repo folder. Finish each with the hand-in before you switch branches.
- In GitHub Desktop, never choose "Leave my changes" for transcript files. Commit them first, or choose "Bring my changes".
- An agent that scans transcripts for secrets prints only masked matches, so a secret the hook missed is not copied into its own transcript.
- If a transcript was deleted, the supervisor rebuilds it from the session's own log with the course's script, never by hand, and says so in Problems found. The script names the file after the branch checked out, so switch to the branch the transcript was saved under first. For Claude Code the log is `~/.claude/projects/<project folder>/<session id>.jsonl`:

    ```bash
    printf '{"session_id":"<session id>","transcript_path":"<log>","hook_event_name":"ManualRestore"}' | python3 .automations/save-transcript.py --tool=claude
    ```

## Feature flow

### Start

1. **Supervisor** runs `git switch main` and `git pull`, then opens a new session in the normal repo folder (never a git worktree) and tells the agent the issue number. For several issues in one pull request, it names the main issue first. If git refuses to switch because of transcript changes, the last session skipped the hand-in: the supervisor does H2 to H4 by hand on the branch they are on first.

    To continue a branch that already exists, the supervisor runs `git switch <branch>` and `git pull` instead, opens a new session, and tells the agent the issue numbers and the step to pick up from. Steps 2 to 4 are skipped unless the work has changed.
2. **Agent** reads each issue with `gh issue view <number>`. Every issue listed under "Needs" must be closed or in the same pull request. If one is not, the agent stops and says which.
3. **Agent** creates the branch `<number>-short-name` from `main`, such as `15-shift-and-report`, with the main issue's number when there are several. It then moves each issue's card to In progress, and touches no other card:

    ```bash
    gh project item-edit --project-id PVT_kwDOE64P884Bvhfe --field-id PVTSSF_lADOE64P884BvhfezhthZOA --single-select-option-id 47fc9ee4 --id <item id>
    ```

    Find the item id with `gh project item-list 141 --owner software-students-fall2026 --format json`. The ids above are for our board's Status field, whose In progress option is `47fc9ee4`.

    If transcript changes came along to the new branch, the supervisor checks them for secrets, and the agent makes the branch's first commit `add transcripts`, as in step 13.
4. **Agent** proposes a plan: the files it will change, the tests it will write, and anything unclear. The **supervisor** approves it, changes it, or rejects it. The agent edits nothing before approval.

### Work

5. **Agent** builds in small steps, with tests. It stops and asks the supervisor when an issue is unclear, when two docs disagree, when the work goes beyond its issues, or when it wants a new package. It never guesses. It adds each real decision to `ai/decisions.md` with the date, who decided, what and the problem it solved, the other options, and why.
6. **Agent** says the work is done only after the tests, `black` and `pylint` pass and it has broken the code on purpose to see a test fail.

### Check

7. **Agent** starts a fresh review subagent and gives it the diff, not its own opinion of it. The subagent looks for bugs, missing tests, broken rules in these docs, leaked secrets and unrequested changes, and edits nothing. Its report is data: the agent checks each finding itself and fixes the real ones.
8. **Agent** gives the supervisor a checklist:
   - one item for each checkbox or criterion in each issue, with the exact command or click that checks it
   - what the review found, and what the agent rejected and why
   - what the agent could not check, such as anything that needs Docker or the live server. The supervisor checks these too, or says in Human verification that they did not.
9. **Supervisor** does every item, reads the diff, and tells the agent what passed and what failed. A failure goes back to step 5. The agent does not go on until the supervisor says every item is checked.

### Commit

10. **Agent** compares its work with `AGENTS.md` and the docs. If a rule is missing, wrong or ignored, it says so in its answer. It does not edit the instructions.
11. **Agent** proposes the commits: which files go in each, and a one-line message for each. The **supervisor** approves, and the agent commits. It stages files by name and never adds `ai/transcripts/` to these commits.
12. **Agent** drafts the pull request description from `.github/pull_request_template.md`. It fills in:
    - Goal: what the supervisor asked for, one `Closes #<number>` line for each issue, what each part of the change does, what it leaves out, and what a reviewer should check
    - Agents used, including the review subagent and its model
    - Problems found

    It asks the **supervisor** to write Supervision and Human verification in their own words, and reminds them what the course expects from the template's notes and their step 9 report. It never writes or suggests sentences for these two sections, and fixes only spelling and grammar in them. It shows the whole draft in its answer.

### Pull request

13. **Supervisor** checks the transcripts for secrets and says so. **Agent** commits them as `add transcripts`, staging the supervisor's own transcript files by name. **Supervisor** pushes the branch.
14. **Agent** fills the Transcripts section with commit permalinks to the transcript files at that commit. It shows the whole description and asks whether to open the pull request. Only after the supervisor says yes does it write the description to a file outside the repo and run `gh pr create --repo software-students-fall2026/final-project-nocnoc --base main --title "<title>" --body-file <file>`. Never the instructor's repo. The guard shows the supervisor the description and asks once more. In Codex the guard blocks the command, and the supervisor runs it. The agent reports the pull request's link. **Supervisor** asks a reviewer in the team chat. The board moves each card to Awaiting review by itself when the pull request links its issue, and to Done when the issue closes.

### Review and merge

15. If the reviewer asks for changes, the **supervisor** has the agent move the cards back to In progress and make the changes on the same branch, repeating steps 5 to 9, 11 and 13. The supervisor updates Supervision and Human verification on the pull request page, does the hand-in, and asks for another review.
16. Once the reviewer approves, the **agent** merges `main` into the branch on the local machine if `main` has moved. If a session ran since the last hand-in, the **supervisor** does the hand-in. They then tell the reviewer the pull request is ready to merge. The repo does not dismiss approvals on a new push, so the approval stands.
17. **Reviewer** merges on the pull request page, only after the supervisor says it is ready. A merge commit is the only method allowed, and it has a one-line message. They check it with `git log -1 --format=%B`. Never fix conflicts on the GitHub website. GitHub closes the issues.
18. **Supervisor** opens the review transcripts pull request (R6) if the reviewer has a review branch, then runs `git switch main` and `git pull`.

## Review flow

**R1.** **Reviewer** finishes any session of their own with the hand-in, runs `git switch main` and `git pull`, and, if they use an agent, switches to a branch from `main` named `review-<pull request number>`, or to that branch again for a later round, and opens a new session in the normal repo folder, under their own GitHub login on their own computer. A review never happens inside a session for another issue.

**R2.** **Reviewer** reads the diff and runs the tests, with their agent if they like. They check that its GitHub Actions run passed and that every change belongs to an issue it closes. If not, they ask for the extra changes to move to a new issue. The agent's comments must say they are AI-generated and name the reviewer. The agent may post only with `gh pr comment`. The reviewer chooses which findings to pass on.

**R3.** **Reviewer** does the hand-in on their review branch. A reviewer without an agent has no branch and skips R3, R5 and R6.

**R4.** **Reviewer** either asks for specific changes, or approves with a short note on what they checked themselves and links to their transcripts at the hand-in commit, if they used an agent. A bare "looks good" does not count. The reviewer posts the review and the approval themselves.

**R5.** For another round, the reviewer starts a new session on the same branch, ending with the hand-in again and linking the new commit.

**R6.** Once the feature pull request has merged, its **supervisor** opens a pull request from `review-<pull request number>` into `main`, titled `review transcripts for #<pull request number>`. It closes no issue. Its description keeps the six sections of the template, one line each: Goal names the feature pull request, Agents used names the reviewer's agents, Supervision and Human verification point to the reviewer's note, Problems found says none or points to the note, and Transcripts links the review transcripts. The **reviewer** approves it, and the **supervisor** merges it with a merge commit. One pull request carries every round, so nothing a review recorded is lost.

## Hand-in

Every agent session ends here, in both flows. After the hand-in, any further work on the branch starts a new session, which ends here too. The `add transcripts` commit the agent makes at step 13 does not replace it: that commit is made from inside the session, so the session's last replies are still left over until the hand-in.

**H1.** Close the agent session. It saves its transcript one last time and never again.

**H2.** Check the new transcript changes for secrets.

**H3.** Commit them yourself as `add transcripts`, staging your own transcript files by name, and push the branch.

**H4.** Point the transcript links at that commit: the Transcripts section of the pull request in the feature flow, or the review note in the review flow. Before the pull request exists, skip this: step 14 links every session's files. Link by commit permalink, because a link to a branch breaks when the branch is deleted.

## Course notes

[Conventions](https://knowledge.kitchen/content/courses/software-engineering/conventions/), [GitHub for collaboration](https://knowledge.kitchen/content/courses/software-engineering/notes/github-for-collaboration/) and `instructions-agentic.md`, whose sections on pull request descriptions, reviews and transcripts these steps follow.
