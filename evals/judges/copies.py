"""Build one copy of the sample project, as a git repo with M2 on a branch."""
import os
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(HERE, "project")
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_AUTHOR_NAME": "Engineer",
    "GIT_AUTHOR_EMAIL": "engineer@example.com",
    "GIT_COMMITTER_NAME": "Engineer",
    "GIT_COMMITTER_EMAIL": "engineer@example.com",
}


def write_files(case, folder, risk="low"):
    """Write the finished project with the case's edits applied, without git."""
    _write_m1(case, folder, risk)
    _overlay("m2", folder)
    for path, old, new in case.old_edits + case.edits:
        _edit(os.path.join(folder, path), old, new)


def build_repo(case, folder, team, risk):
    """Commit M1 on main and M2 on a branch, with the team's .claude folder. Returns both SHAs."""
    _write_m1(case, folder, risk)
    ignore = shutil.ignore_patterns("worktrees", "settings.local.json", "__pycache__")
    shutil.copytree(os.path.join(team, ".claude"), os.path.join(folder, ".claude"), ignore=ignore)
    with open(os.path.join(folder, ".gitignore"), "w") as file:
        file.write("__pycache__/\n")
    git(folder, "init", "-q", "-b", "main")
    base = _commit(folder, "M1: read the CSV, equal splits, balances")
    git(folder, "switch", "-q", "-c", "m2")
    write_files(case, folder, risk)
    return base, _commit(folder, "M2: percent splits, settle, report")


def _write_m1(case, folder, risk):
    _overlay("m1", folder)
    _edit(os.path.join(folder, "PLAN.md"), "{{RISK}}", risk)
    for path, old, new in case.old_edits:
        _edit(os.path.join(folder, path), old, new)


def _overlay(part, folder):
    ignore = shutil.ignore_patterns("__pycache__")
    shutil.copytree(os.path.join(PROJECT, part), folder, dirs_exist_ok=True, ignore=ignore)


def _edit(path, old, new):
    with open(path, encoding="utf-8") as file:
        text = file.read()
    if text.count(old) != 1:
        raise ValueError(f"{path}: expected this text once, found it {text.count(old)} times: {old!r}")
    with open(path, "w", encoding="utf-8") as file:
        file.write(text.replace(old, new))


def _commit(folder, message):
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", message)
    return git(folder, "rev-parse", "HEAD")


def git(folder, *args):
    env = {**os.environ, **GIT_ENV}
    done = subprocess.run(["git", *args], cwd=folder, env=env, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout.strip()
