#!/usr/bin/env python3
"""PreToolUse hook: hold the team's subagents to the role rules in their prompts.

- Planning and judging roles may write only the files they own.
- No team role may stage everything or force-push; judging roles may not commit.

The main session and agents outside the team are never affected. This catches
drift, it isn't a sandbox: a shell redirect (`echo x > src/app.py`) gets through.

Exit 0 = no opinion (the normal permission flow applies). Exit 2 = blocked, and
stderr is shown to the agent.
"""
import fnmatch
import json
import os
import shlex
import sys
import tempfile

# Paths are relative to the repo root. Keep in step with the README's shared-files table.
MAY_WRITE = {
    "pm": ["PLAN.md", "requirements.md", "contracts.md", "rubric.md", "evals/*"],
    "ceo": ["decisions.md", "PLAN.md"],
    "chief-of-staff": ["memos/*", "learnings.md"],
    "reviewer": ["review.md", "evals/golden.md", "logs/*", "checks/*", "decisions.md"],
    "qa": ["reviews/*", "review.md", "evals/golden.md"],
    "security": ["board/security.md"],
    "board-cto": ["board/cto.md"],
    "board-cpo": ["board/cpo.md"],
    "board-cro": ["board/cro.md"],
    "board-cmo": ["board/cmo.md"],
    "board-cco": ["board/cco.md"],
}
BUILDERS = {"engineer", "ux-designer", "devops", "tech-writer"}

SEPARATORS = ";&|()\n"
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}


def inside(path, folder):
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def git_root(path):
    folder = os.path.dirname(path)
    while True:
        if os.path.exists(os.path.join(folder, ".git")):
            return folder
        parent = os.path.dirname(folder)
        if parent == folder:
            return None
        folder = parent


def check_write(role, target, cwd, project, scratchpad):
    allowed = MAY_WRITE.get(role)
    if allowed is None or not target:
        return None
    path = os.path.realpath(os.path.join(cwd, target))
    project = os.path.realpath(project)

    # Probes and fresh clones in a temp folder are fine, as long as that isn't the project.
    temp_dirs = ["/tmp", tempfile.gettempdir()] + ([scratchpad] if scratchpad else [])
    if not inside(path, project) and any(inside(path, os.path.realpath(t)) for t in temp_dirs):
        return None

    # The git root covers worktrees; the project folder covers a project inside a larger repo.
    for base in {git_root(path) or project, project, os.path.realpath(cwd)}:
        relative = os.path.relpath(path, base)
        if any(fnmatch.fnmatchcase(relative, pattern) for pattern in allowed):
            return None
    return (
        f"Blocked: {role} may only write {', '.join(allowed)} (tried {target}). "
        "Report the change to the role that owns the file instead of making it."
    )


def git_commands(command):
    """Yield (subcommand, arguments) for each git call, ignoring text inside quotes."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=SEPARATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    words = []
    for token in [*lexer, ";"]:
        if token and not set(token) <= set(SEPARATORS):
            words.append(token)
            continue
        while words and "=" in words[0]:  # FOO=1 git ...
            words.pop(0)
        if words and os.path.basename(words[0]) == "git":
            rest = words[1:]
            while rest and rest[0].startswith("-"):
                rest = rest[2:] if rest[0] in GIT_OPTIONS_WITH_VALUE else rest[1:]
            if rest:
                yield rest[0], rest[1:]
        words = []


def has_flag(args, short, *long):
    return any(
        a in long or (a.startswith("-") and not a.startswith("--") and short in a[1:]) for a in args
    )


def check_bash(role, command):
    if role not in MAY_WRITE and role not in BUILDERS:
        return None
    try:
        calls = list(git_commands(command))
    except ValueError:  # unbalanced quotes: leave it to the shell
        return None
    for sub, args in calls:
        if role in MAY_WRITE and sub in {"add", "commit", "push"}:
            return f"Blocked: {role} doesn't commit or push. The main session commits your files."
        if sub == "add" and (has_flag(args, "A", "--all") or {".", "./", ":/", "*"} & set(args)):
            return "Blocked: other agents may share this checkout. Add your own files by explicit path."
        # -m takes a value, so only look at flags before the message.
        if sub == "commit" and ("--all" in args or (args and args[0] in {"-a", "-am"})):
            return "Blocked: commit only your own files. Add them by explicit path first."
        if sub == "push" and has_flag(args, "f", "--force"):
            return "Blocked: no force-push. Report the diverged branch to the main session."
    return None


def main():
    event = json.load(sys.stdin)
    role = event.get("agent_type") or ""
    tool = event.get("tool_name") or ""
    args = event.get("tool_input") or {}
    cwd = event.get("cwd") or os.getcwd()
    if tool == "Bash":
        problem = check_bash(role, args.get("command") or "")
    else:
        target = args.get("file_path") or args.get("notebook_path") or ""
        project = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
        problem = check_write(role, target, cwd, project, event.get("scratchpad_dir"))
    if problem:
        print(problem, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
