"""Runs before every agent tool call.

It blocks what an agent must never do, and asks a human about what needs one.
The tool call arrives as JSON on stdin. Exit code 2 blocks the call.
Usage: guard.py --tool=claude, --tool=codex or --tool=copilot
"""

import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

DENY = "deny"
ASK = "ask"

HUMANS_ONLY = "Only a human does this. Stop and ask your supervisor."
TEAM_REPOSITORY = "software-students-fall2026/final-project-nocnoc"
OPEN_PULL_REQUEST = (
    "Opening a pull request. Say yes only if you wrote Supervision and Human"
    " verification and approved this description."
)
CREATE_SUBCOMMANDS = ("create", "new")

# A secret file name such as .env or id_rsa. The .env.example file is fine.
SECRET_FILE = re.compile(
    r"""
    (^|[\s/'"=:])
    (
        \.env(\.(?!example)[\w.-]*)?
        | [\w.-]*\.pem
        | id_rsa | id_ed25519 | id_ecdsa
        | \.docker/config\.json
        | \.aws/credentials
    )
    ($|[\s'";|&)])
    """,
    re.VERBOSE | re.IGNORECASE,
)

# Commands that print secrets without naming a file.
SECRET_COMMAND = re.compile(
    r"(^|[;&|]\s*)(printenv|env)\s*($|[;&|])"
    r"|\bdocker\s+compose\s+config\b"
    r"|\bdocker\s+inspect\b"
    r"|\bgh\s+auth\s+token\b",
    re.IGNORECASE,
)

COMMIT_MESSAGE = re.compile(r"""-m\s*(?:"[^"]*"|'[^']*')""")
ENV_FILE_FLAG = re.compile(r"--env-file[ =]\S+")

GH_PULL_REQUEST_ACTION = re.compile(
    r"\bgh\b[^|;&]*?\bpr\s+(merge|review|edit|close|ready|reopen)\b"
)
# A short flag can carry its value, as in -XPOST or -ftitle=x.
GH_API_THAT_CHANGES = re.compile(
    r"\bgh\s+api\b.*\s(-[XfF]|--method\b|--field\b|--raw-field\b|--input\b)"
)
GH_SETTINGS = re.compile(
    r"\bgh\s+(secret|variable|ruleset)\b|\bgh\s+repo\s+(edit|delete)\b"
)

CHANGES_A_FILE = re.compile(
    r"(\bsed\s+-i|\btee\b|\brm\b|\bmv\b|\bcp\b|\bchmod\b"
    r"|\btruncate\b|\bperl\s+-pi\b|\bgit\s+rm\b)"
)
REDIRECT = re.compile(r"&?>+[|&]?|<>")
CHANGES_DIRECTORY = re.compile(r"\b(cd|pushd)\b")
PATCH_FILE_LINE = re.compile(r"^\*\*\* (?:Update|Add|Delete) File: (.+)$", re.MULTILINE)
MAIN_BRANCH = re.compile(r"(^|:)(refs/heads/)?(main|master)$")
SHELL_BREAK = re.compile(r"[&|;()]+")
SHORT_FLAGS_WITH_N = re.compile(r"-[a-zA-Z]*n[a-zA-Z]*")
HOOKS_PATH_SETTING = re.compile(r"core\.hooksPath", re.IGNORECASE)
HOOKS_PATH_READS = (
    "git config core.hookspath",
    "git config --get core.hookspath",
    "git config get core.hookspath",
)

NEVER_CHANGE = (".automations/", "ai/transcripts")
ASK_BEFORE_CHANGING = (
    ".claude/",
    ".codex/",
    ".cursor/",
    ".github/",
    ".githooks/",
    ".guard/",
    "AGENTS.md",
    "CLAUDE.md",
    "humans.md",
    "Caddyfile",
    "docker-compose",
    "deploy.sh",
)

READ_ONLY_TOOLS = ("Read", "Grep", "Glob", "view")
PATH_KEYS = ("file_path", "path", "filePath", "notebook_path")
PROTECTED_BRANCHES = ("main", "master")
GIT_OPTIONS_WITH_A_VALUE = ("-C", "-c", "--git-dir", "--work-tree")
FORCE_FLAGS = ("-f", "--force", "--force-with-lease", "--delete", "--mirror")
MESSAGE_FLAGS = ("-m", "--message")


def deny(reason):
    return DENY, reason


def ask(reason):
    return ASK, reason


def shell_words(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    return list(lexer)


def split_words(command):
    try:
        return shell_words(command)
    except ValueError:
        return command.split()


def until_shell_break(words):
    for position, word in enumerate(words):
        if SHELL_BREAK.fullmatch(word):
            return words[:position]

    return words


def drop_git_options(arguments):
    while arguments and arguments[0].startswith("-"):
        how_many = 2 if arguments[0] in GIT_OPTIONS_WITH_A_VALUE else 1
        arguments = arguments[how_many:]

    return arguments


def find_git_calls(command):
    """Return the arguments of every git call, such as ["push", "origin", "main"]."""
    words = split_words(command)
    calls = []

    for position, word in enumerate(words):
        if word == "git":
            arguments = until_shell_break(words[position + 1 :])
            calls.append(drop_git_options(arguments))

    return calls


def check_push(flags):
    if any(flag in FORCE_FLAGS or flag.startswith("+") for flag in flags):
        return deny("Never force-push, mirror or delete a remote branch.")

    if any(MAIN_BRANCH.search(flag) for flag in flags):
        return deny("Never push to main.")

    return deny(HUMANS_ONLY)


def check_commit(flags, command):
    messages = [flag for flag in flags if flag in MESSAGE_FLAGS]

    if any(SHORT_FLAGS_WITH_N.fullmatch(flag) for flag in flags):
        return deny("Never skip a hook with -n.")

    if "--amend" in flags:
        return deny("Never amend. Make a new commit.")

    if len(messages) > 1 or "<<" in command:
        return deny("A commit message is one line. No second -m and no heredoc.")

    if any("\n" in flag for flag in flags):
        return deny("A commit message is one line.")

    if re.search(r"co-authored-by", command, re.IGNORECASE):
        return deny("No Co-Authored-By trailer. Name the agent in the pull request.")

    return None


def check_forbidden(subcommand, flags, command):
    if "--no-verify" in flags:
        return deny("Never skip a hook with --no-verify.")

    if subcommand == "rebase" or (subcommand == "pull" and "--rebase" in flags):
        return deny("Never rebase.")

    if subcommand == "worktree" and "add" in flags:
        return deny(
            "Never use a git worktree. The commit hook cannot read messages there."
        )

    reads_hooks_path = " ".join(command.split()).lower() in HOOKS_PATH_READS
    if HOOKS_PATH_SETTING.search(command) and not reads_hooks_path:
        return deny("Never change the git hooks path.")

    return None


def check_branch(subcommand, branch):
    if subcommand in ("commit", "push") and branch in PROTECTED_BRANCHES:
        return deny("Never commit or push on main. Make a feature branch first.")

    return None


def check_git_call(arguments, command, branch):
    if not arguments:
        return None

    subcommand, flags = arguments[0], arguments[1:]

    verdict = check_forbidden(subcommand, flags, command) or check_branch(
        subcommand, branch
    )
    if verdict:
        return verdict

    if subcommand == "push":
        return check_push(flags)

    if subcommand == "commit":
        return check_commit(flags, command)

    if subcommand == "clean" or (subcommand == "reset" and "--hard" in flags):
        return ask("This throws work away.")

    return None


def check_git(command, branch):
    verdicts = [
        check_git_call(arguments, command, branch)
        for arguments in find_git_calls(command)
    ]

    return combine(verdicts)


def check_secrets(text):
    if SECRET_FILE.search(text):
        return deny("Never read or print .env or key files.")

    return None


def check_secret_command(command):
    text = COMMIT_MESSAGE.sub("", command)
    text = ENV_FILE_FLAG.sub("", text)

    if SECRET_COMMAND.search(text):
        return deny("Never print the environment or secrets.")

    return check_secrets(text)


def check_github(command):
    if GH_PULL_REQUEST_ACTION.search(command) or GH_API_THAT_CHANGES.search(command):
        return deny(HUMANS_ONLY)

    if GH_SETTINGS.search(command):
        return deny(HUMANS_ONLY)

    return None


def files_written(command):
    """Return what a command writes to: all of it, or only its redirect targets."""
    if CHANGES_A_FILE.search(command):
        return command

    try:
        words = shell_words(command)
    except ValueError:
        return command if ">" in command else ""

    targets = [
        target
        for word, target in zip(words, words[1:])
        if REDIRECT.fullmatch(word) and not (target.isdigit() or target == "-")
    ]
    relative = any(not target.startswith(("/", "~")) for target in targets)
    if relative and CHANGES_DIRECTORY.search(command):
        return command

    return " ".join(targets)


def check_protected_files_in_command(command):
    written = files_written(command)

    for folder in NEVER_CHANGE:
        if folder in written:
            return deny(f"Never change {folder}")

    if any(name in written for name in ASK_BEFORE_CHANGING):
        return ask("Only change this file when the issue says to.")

    return None


def check_command(command, branch):
    checks = (
        check_secret_command,
        check_github,
        check_protected_files_in_command,
    )

    # The pull request check runs first, so its question shows the description.
    verdicts = [check_pull_requests(command, branch)]
    verdicts += [check(command) for check in checks]
    verdicts.append(check_git(command, branch))

    return combine(verdicts)


def combine(verdicts):
    """Deny if any check denies. Otherwise ask with every check's reason."""
    verdict = pick_strongest(verdicts)
    if not verdict or verdict[0] == DENY:
        return verdict

    reasons = [verdict[1] for verdict in verdicts if verdict]

    return ask("\n\n".join(reasons))


def check_pull_requests(command, branch):
    verdicts = []

    for flags in find_pull_request_calls(command):
        verdicts.append(check_pull_request(flags, branch))

    return pick_strongest(verdicts)


def find_pull_request_calls(command):
    """Return the flags of every real gh pr create call, such as ["-B", "main"]."""
    words = split_words(command)
    calls = []

    for position, word in enumerate(words):
        if word != "gh":
            continue

        flags = read_pull_request_flags(until_shell_break(words[position + 1 :]))
        if flags is not None:
            calls.append(flags)

    return calls


def read_pull_request_flags(arguments):
    """Return the words around "pr create" in one gh call, or None for another call."""
    if "pr" not in arguments:
        return None

    position = arguments.index("pr") + 1
    if position == len(arguments) or arguments[position] not in CREATE_SUBCOMMANDS:
        return None

    return arguments[: position - 1] + arguments[position + 1 :]


def check_pull_request(flags, branch):
    if values_of(flags, ("--repo", "-R")) != [TEAM_REPOSITORY]:
        return deny(f"Open a pull request only with one --repo {TEAM_REPOSITORY}.")

    if values_of(flags, ("--base", "-B")) != ["main"]:
        return deny("Open a pull request only with one --base main.")

    if values_of(flags, ("--head", "-H")) not in ([], [branch]):
        return deny("Open a pull request only for the branch you are on.")

    return ask(f"{OPEN_PULL_REQUEST}\n\n{read_description(flags)}")


def values_of(flags, names):
    """Return every value given to a flag, in any spelling, such as -Rx or --repo=x."""
    values = []
    short_names = [name for name in names if len(name) == 2]

    for position, flag in enumerate(flags):
        name, equals, attached = flag.partition("=")
        if equals and name in names:
            values.append(attached)
        elif flag in names:
            values.append(next_word(flags, position))
        elif flag[:2] in short_names and len(flag) > 2:
            values.append(flag[2:])

    return values


def next_word(words, position):
    if position + 1 < len(words):
        return words[position + 1]

    return ""


def read_description(flags):
    """Return the --body-file text, so the supervisor reads what gets opened."""
    for path in values_of(flags, ("--body-file", "-F")):
        try:
            return Path(path).read_text(encoding="utf-8")
        except OSError:
            pass

    return "The description could not be shown. Read it before you say yes."


def check_path(path, tool):
    path = path.replace("\\", "/")

    verdict = check_secrets(path)
    if verdict or tool in READ_ONLY_TOOLS:
        return verdict

    for folder in NEVER_CHANGE:
        if folder in path:
            return deny(f"Never change {folder}")

    if any(name in path for name in ASK_BEFORE_CHANGING):
        return ask("Only change this file when the issue says to.")

    return None


def read_tool_call(data):
    """Return the tool name, the shell command, and the file paths of a tool call."""
    tool = data.get("tool_name") or data.get("toolName") or ""
    arguments = data.get("tool_input") or data.get("toolArgs") or {}

    if isinstance(arguments, str):
        arguments = json.loads(arguments)

    command = arguments.get("command") or arguments.get("cmd") or ""
    if isinstance(command, list):
        command = " ".join(command)

    patch = command or arguments.get("input") or ""
    paths = [arguments[key] for key in PATH_KEYS if isinstance(arguments.get(key), str)]
    paths += [path for path in arguments.get("files", []) if isinstance(path, str)]
    paths += PATCH_FILE_LINE.findall(patch)

    return tool, command, paths


def pick_strongest(verdicts):
    verdicts = [verdict for verdict in verdicts if verdict]

    for verdict in verdicts:
        if verdict[0] == DENY:
            return verdict

    return verdicts[0] if verdicts else None


def check_call(data, branch=""):
    tool, command, paths = read_tool_call(data)
    is_patch = command.startswith("*** Begin Patch")

    verdicts = [check_path(path, tool) for path in paths]
    if command and not is_patch:
        verdicts.append(check_command(command, branch))

    return pick_strongest(verdicts)


def current_branch():
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""

    return result.stdout.strip()


def which_tool():
    for argument in sys.argv:
        if argument.startswith("--tool="):
            return argument.split("=", 1)[1]

    return "claude"


def answer_ask(reason):
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": reason,
                }
            }
        )
    )


def block(reason):
    print(reason, file=sys.stderr)
    sys.exit(2)


def main():
    try:
        verdict = check_call(json.load(sys.stdin), current_branch())
    except (ValueError, AttributeError, TypeError) as error:
        block(f"Guard could not read this call, so it is blocked: {error}")

    if not verdict:
        return

    decision, reason = verdict

    if decision == DENY:
        block(reason)

    # Codex cannot ask, so it blocks whatever would ask.
    if which_tool() == "codex":
        block(f"{reason} Codex cannot ask, so a human must do this.")

    answer_ask(reason)


if __name__ == "__main__":
    main()
