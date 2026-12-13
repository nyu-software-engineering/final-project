import importlib.util
import json
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

GUARD_PATH = Path(__file__).parent.parent / ".guard" / "guard.py"

spec = importlib.util.spec_from_file_location("guard", GUARD_PATH)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


def run_bash(command, branch="setup"):
    call = {"tool_name": "Bash", "tool_input": {"command": command}}
    return guard.check_call(call, branch)


def run_tool(tool_name, **arguments):
    return guard.check_call({"tool_name": tool_name, "tool_input": arguments})


def decision_of(verdict):
    return verdict[0] if verdict else None


@pytest.mark.parametrize(
    "command",
    [
        "cat .env",
        "cat .ENV",
        "cat ./app/.env.local",
        "git show HEAD:.env",
        "cat ~/.ssh/id_ecdsa",
        "printenv",
        "docker compose config",
        "gh auth token",
        "git rebase main",
        "git -C . rebase main",
        "git pull --rebase",
        "git status && git push --force origin work",
        "git push --mirror",
        "git push origin HEAD:main",
        "git push origin HEAD:refs/heads/main",
        "git push -f",
        "git commit --no-verify -m x",
        "git commit -n -m x",
        "git commit -nm x",
        "git commit --amend -m x",
        'git commit -m "one" -m "two"',
        'git commit -m "one\n\nCo-Authored-By: someone"',
        'git commit -m "$(cat <<EOF\none\nEOF\n)"',
        "git -c core.hooksPath=/dev/null commit -m x",
        "git config core.hooksPath /dev/null",
        "git config --unset core.hooksPath",
        "git config --add core.hooksPath /dev/null",
        "git config set core.hooksPath /dev/null",
        "echo /dev/null | xargs git config core.hooksPath",
        "git config core.hooksPath; bash -c 'git config core.hooksPath /dev/null'",
        "git worktree add ../other",
        "gh pr merge 3",
        "gh -R a/b pr merge 3",
        "gh pr review 3 --approve",
        "gh api -X DELETE repos/a/b/branches/main/protection",
        "gh api graphql -f query=mutation",
        "gh secret set X",
        "echo x > ai/transcripts/me/a.jsonl",
        "echo x >> ai/transcripts/me/a.jsonl",
        "echo x>ai/transcripts/me/a.jsonl",
        "cat a &> ai/transcripts/me/a.jsonl",
        "grep x a 2> ai/transcripts/me/a.jsonl",
        "exec 3> ai/transcripts/me/a.jsonl",
        "echo x 1<> ai/transcripts/me/a.jsonl",
        "cd ai/transcripts/me && echo x > a.jsonl",
        "echo x > '.automations/save-transcript.py'",
        'echo "x > ai/transcripts/me/a.jsonl',
        "git rm -r ai/transcripts",
        "rm ai/transcripts/me/a.jsonl",
    ],
)
def test_bad_command_is_blocked(command):
    assert decision_of(run_bash(command)) == "deny"


@pytest.mark.parametrize(
    "command",
    [
        "cat .env.example",
        "pytest -q",
        'git commit -m "add stamps"',
        "git commit -m 'ignore .env in docker'",
        "git add ai/transcripts/me 2>&1 && git commit -m 'add transcripts'",
        "git status",
        "git log --oneline -5",
        "docker compose --env-file .env up -d",
        "gh api repos/o/r/pulls/3/reviews",
        "gh pr view 3",
        "git config core.hooksPath",
        "git config --get core.hooksPath",
        "git config get core.hooksPath",
        "awk 'NR>1' ai/transcripts/me/a.jsonl",
        "grep -c REDACTED ai/transcripts/me/a.jsonl > /tmp/scan.txt",
        "grep x ai/transcripts/me/a.jsonl 2>&1",
        "cd game-web && pytest -q 2>&1; git diff -- . ':!ai/transcripts'",
        "cd game-web && grep -r x ../ai/transcripts > /tmp/scan.txt",
    ],
)
def test_good_command_is_allowed(command):
    assert run_bash(command) is None


@pytest.mark.parametrize(
    "command",
    [
        "git reset --hard",
        "git clean -fd",
        "sed -i '' s/a/b/ .claude/settings.json",
        "echo x > AGENTS.md",
        "echo x >> .github/workflows/game-web.yml",
    ],
)
def test_risky_command_asks_a_human(command):
    assert decision_of(run_bash(command)) == "ask"


@pytest.mark.parametrize("command", ['git commit -m "x"', "git push origin feature"])
def test_commit_or_push_on_main_is_blocked(command):
    assert decision_of(run_bash(command, branch="main")) == "deny"


def test_reading_env_file_is_blocked():
    assert decision_of(run_tool("Read", file_path="/work/app/.env")) == "deny"


def test_reading_env_on_windows_is_blocked():
    assert decision_of(run_tool("Read", file_path="C:\\work\\.env")) == "deny"


def test_transcript_edit_is_blocked():
    assert (
        decision_of(run_tool("Edit", file_path="/w/ai/transcripts/me/a.jsonl"))
        == "deny"
    )


def test_notebook_edit_of_transcript_is_blocked():
    path = "/w/ai/transcripts/me/a.ipynb"
    assert decision_of(run_tool("NotebookEdit", notebook_path=path)) == "deny"


def test_copilot_edit_list_is_checked():
    files = ["/w/docs/a.md", "/w/.automations/config.json"]
    assert decision_of(run_tool("editFiles", files=files)) == "deny"


def test_workflow_edit_asks_a_human():
    path = "/work/.github/workflows/game-web.yml"
    assert decision_of(run_tool("Edit", file_path=path)) == "ask"


def test_writing_about_env_in_a_doc_is_allowed():
    call = {
        "tool_name": "Write",
        "tool_input": {"file_path": "/work/docs/a.md", "content": "copy .env.example"},
    }
    assert guard.check_call(call) is None


def test_unreadable_call_is_blocked():
    result = subprocess.run(
        [sys.executable, str(GUARD_PATH)],
        input="not json",
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2


def run_guard_as(tool, command):
    call = {"tool_name": "Bash", "tool_input": {"command": command}}
    return subprocess.run(
        [sys.executable, str(GUARD_PATH), f"--tool={tool}"],
        input=json.dumps(call),
        capture_output=True,
        text=True,
        check=False,
    )


def test_codex_cannot_ask_so_other_risks_are_blocked():
    assert run_guard_as("codex", "git reset --hard").returncode == 2


@pytest.mark.parametrize(
    "command",
    [
        "git push -u origin feature",
        "gh pr edit 42 --body x",
        "gh pr close 42",
    ],
)
def test_agent_never_pushes_or_changes_a_pull_request(command):
    assert decision_of(run_bash(command)) == "deny"


TEAM = "--repo software-students-fall2026/final-project-nocnoc"
INSTRUCTOR = "nyu-software-engineering/final-project"


@pytest.fixture(name="description")
def make_description(tmp_path):
    path = tmp_path / "pr.md"
    path.write_text("## Human verification\n\nI ran it.\n")

    # Quoted, so the backslashes of a Windows path survive, as they do in bash.
    return shlex.quote(str(path))


def pull_request(template, description):
    return template.format(team=TEAM, instructor=INSTRUCTOR, file=description)


@pytest.mark.parametrize(
    "template",
    [
        "gh pr create {team} --base main --title x --body-file {file}",
        "gh pr create -R software-students-fall2026/final-project-nocnoc"
        " -B main -F {file}",
        "gh pr create --repo=software-students-fall2026/final-project-nocnoc"
        " --base=main --body-file={file}",
        "gh pr new {team} -B main -F {file}",
        "gh pr create {team} -B main -H setup -F {file}",
        "gh pr create {team} -B main --fill",
    ],
    ids=[
        "long_flags",
        "short_flags",
        "equals_signs",
        "new",
        "head_is_this_branch",
        "fill",
    ],
)
def test_opening_a_pull_request_asks_the_supervisor(description, template):
    assert decision_of(run_bash(pull_request(template, description))) == "ask"


def test_the_question_shows_the_description(description):
    verdict = run_bash(f"gh pr create {TEAM} --base main --body-file {description}")

    assert "## Human verification\n\nI ran it." in verdict[1]


def test_the_question_says_when_it_cannot_show_the_description():
    verdict = run_bash(f"gh pr create {TEAM} --base main --body-file missing.md")

    assert "could not be shown" in verdict[1]


@pytest.mark.parametrize(
    "template, reason",
    [
        ("gh pr create --base main -F {file}", "one --repo"),
        ("gh pr create --repo {instructor} --base main -F {file}", "one --repo"),
        ("gh pr create {team} --repo {instructor} --base main -F {file}", "one --repo"),
        ("gh pr create {team} -R{instructor} --base main -F {file}", "one --repo"),
        ("gh -R {instructor} pr create {team} --base main -F {file}", "one --repo"),
        ("echo {team} --base main -F {file}; gh pr create --fill", "one --repo"),
        ("gh pr create --fill; echo {team} --base main -F {file}", "one --repo"),
        ('gh pr "create" --fill', "one --repo"),
        ("gh pr create {team} -F {file}", "one --base"),
        ("gh pr create {team} --base main --base evil -F {file}", "one --base"),
        ("gh pr create {team} --base main -H other -F {file}", "branch you are on"),
        ("git clean -n; gh pr create --fill", "one --repo"),
    ],
    ids=[
        "no_repo",
        "instructor_repo",
        "second_repo",
        "attached_repo",
        "global_repo",
        "flags_of_an_earlier_command",
        "flags_of_a_later_command",
        "quoted_create",
        "no_base",
        "second_base",
        "other_head",
        "after_an_ask",
    ],
)
def test_pull_request_not_aimed_at_our_main_is_blocked(description, template, reason):
    verdict = run_bash(pull_request(template, description))

    assert decision_of(verdict) == "deny"
    assert reason in verdict[1]


def test_another_question_does_not_hide_the_pull_request(description):
    verdict = run_bash(f"git clean -n; gh pr create {TEAM} -B main -F {description}")

    assert decision_of(verdict) == "ask"
    assert verdict[1].startswith("Opening a pull request")
    assert "This throws work away." in verdict[1]


def test_a_git_question_does_not_hide_a_push():
    verdict = run_bash("git clean -n && git push origin setup")

    assert decision_of(verdict) == "deny"


def test_pull_request_does_not_hide_a_push(description):
    verdict = run_bash(f"gh pr create {TEAM} -B main -F {description} && git push")

    assert decision_of(verdict) == "deny"


@pytest.mark.parametrize(
    "command",
    ['git commit -m "let agents run gh pr create"', "grep -n 'gh pr create' AGENTS.md"],
)
def test_mentioning_a_pull_request_command_is_not_a_call(command):
    assert run_bash(command, branch="8-freeze-contract") is None


@pytest.mark.parametrize(
    "command",
    [
        "gh api repos/o/r/pulls -fhead=a -fbase=main -ftitle=t",
        "gh api repos/o/r/pulls/1 -XPATCH -fbody=x",
    ],
)
def test_gh_api_with_attached_flags_is_blocked(command):
    assert decision_of(run_bash(command)) == "deny"


def test_codex_cannot_ask_so_a_pull_request_is_blocked(description):
    command = f"gh pr create {TEAM} --base main --body-file {description}"

    assert run_guard_as("codex", command).returncode == 2


@pytest.mark.parametrize(
    "command",
    ["gh pr list --search review-requested:@me", "gh pr view 42", "gh pr diff 42"],
)
def test_reading_pull_requests_is_allowed(command):
    assert run_bash(command) is None


def test_push_exits_with_a_block_in_every_tool():
    for tool in ("claude", "codex", "copilot"):
        assert run_guard_as(tool, "git push -u origin feature").returncode == 2
