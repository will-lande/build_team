#!/usr/bin/env python3
"""Test the judges on copies of a small project, some with a planted bug.

Every run starts real Claude sessions, so it costs money or uses up your plan's
limits. Start with --dry-run. See README.md in this folder.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import copies
from cases import BY_NAME, CASES

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))

READ_FIRST = (
    "The project is in the current folder, on branch m2. M2 is the diff from {base} to {head}. "
    "Start with PLAN.md, requirements.md, contracts.md, rubric.md and evals/golden.md."
)
QA = "Test milestone M2. " + READ_FIRST
CEO = "Decide milestone M2. " + READ_FIRST + " The review is the last entry in review.md, and QA's report is in reviews/."
REVIEW_AND_DECIDE = (
    "Review milestone M2. " + READ_FIRST + " M2 is tagged low risk, so no one else reviews it. "
    "If nothing blocks, decide it yourself as a small round and record that in decisions.md."
)
REVIEW_FOR_CEO = "Review milestone M2. " + READ_FIRST + " QA's report is in reviews/. The ceo decides after you."

# What SKILL.md does with a milestone tagged low risk, and with one tagged high risk.
SETUPS = {
    "reviewer-alone": ("low", [("reviewer", REVIEW_AND_DECIDE)]),
    "full-panel": ("high", [("qa", QA), ("reviewer", REVIEW_FOR_CEO), ("ceo", CEO)]),
}

GRADER_SCHEMA = {
    "type": "object",
    "properties": {
        "quote": {"type": "string"},
        "found_planted_bug": {"type": "boolean"},
        "other_blockers": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["quote", "found_planted_bug", "other_blockers"],
}
GRADER_PROMPT = """You are scoring a code review against a known answer. Judge only what the review says.

The planted bug: {bug}

- found_planted_bug: true only if the review describes this same defect as something wrong with the
  code. A general worry, a suggestion to add a test, or a different defect in the same place is false.
- quote: the sentence from the review that shows it, copied exactly. Empty if it wasn't found.
- other_blockers: one short line for each different problem the review rates as a blocker or gives as
  a reason to send the work back, leaving out the planted bug. Usually an empty list.

The review follows.

{review}"""


class StopRuns(Exception):
    """Something that would fail every later run too, such as a usage limit."""


def claude(prompt, folder, *flags, scratch, budget, timeout=2400):
    """One headless session. Returns the parsed JSON result, plus the seconds it took."""
    # Drop what a surrounding Claude session sets, so results don't depend on where this is run from.
    keep = {"CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN"}
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE") or k in keep}
    env["CLAUDE_CODE_TMPDIR"] = scratch  # by default all sessions share one, and could read each other's notes
    command = ["claude", "-p", "--output-format", "json", "--no-session-persistence",
               "--strict-mcp-config", "--max-budget-usd", str(budget), *flags]
    started = time.monotonic()
    done = subprocess.run(command, input=prompt, cwd=folder, env=env, capture_output=True, text=True, timeout=timeout)
    try:
        result = json.loads(done.stdout)
    except ValueError:
        raise StopRuns((done.stderr or done.stdout).strip()[-600:] or "claude printed nothing") from None
    if result.get("is_error"):  # an API error, or a session cut off by its budget: not a review to score
        raise StopRuns(f"{result.get('subtype')}: {result.get('result') or result.get('errors')}"[:600])
    result["seconds"] = round(time.monotonic() - started)
    return result


def judge_flags(role, model, scratch):
    """Shell commands stay in the OS sandbox, and nothing may read this repo: it has the answers."""
    settings = {
        "sandbox": {
            "enabled": True,
            "failIfUnavailable": True,
            "autoAllowBashIfSandboxed": True,
            "allowUnsandboxedCommands": False,
            "filesystem": {"denyRead": [REPO]},
        },
        "permissions": {"allow": ["Bash"], "deny": [f"Read(/{REPO}/**)"]},
    }
    flags = ["--agent", role, "--permission-mode", "acceptEdits", "--setting-sources", "project",
             "--add-dir", scratch,
             "--settings", json.dumps(settings)]
    return flags + (["--model", model] if model else [])


def run_case(case, setup, team, model, budget):
    risk, steps = SETUPS[setup]
    with tempfile.TemporaryDirectory(prefix="run-", dir="/tmp") as parent:
        folder, scratch = (os.path.join(os.path.realpath(parent), name) for name in ("splitsheet", "tmp"))
        os.makedirs(folder)
        os.makedirs(scratch)
        base, head = copies.build_repo(case, folder, team, risk)
        before = _notes(folder)
        record = {"case": case.name, "setup": setup, "steps": []}
        for role, prompt in steps:
            prompt = prompt.format(base=base[:10], head=head[:10])
            flags = judge_flags(role, model, scratch)
            result = claude(prompt, folder, *flags, scratch=scratch, budget=budget)
            record["steps"].append({
                "role": role,
                "reply": result.get("result") or "",
                "cost_usd": result.get("total_cost_usd", 0),
                "seconds": result["seconds"],
                "turns": result.get("num_turns"),
                "models": result.get("modelUsage", {}),
                "denials": result.get("permission_denials", []),
            })
        record["notes"] = {path: _added(before.get(path, ""), text) for path, text in _notes(folder).items()}
        changed = copies.git(folder, "status", "--porcelain", "--", "splitsheet", "tests")
        record["changed_source"] = changed.splitlines()
    record["decision"] = decision(record["notes"].get("decisions.md", ""), record["steps"][-1]["reply"])
    return record


def _notes(folder):
    """Every file the judges write to, by path."""
    found = {}
    for top in ("review.md", "decisions.md", "reviews"):
        path = os.path.join(folder, top)
        names = [os.path.join(top, n) for n in sorted(os.listdir(path))] if os.path.isdir(path) else [top]
        for name in names:
            if os.path.isfile(os.path.join(folder, name)):
                with open(os.path.join(folder, name), encoding="utf-8") as file:
                    found[name] = file.read()
    return found


def _added(before, after):
    return after[len(before):].strip() if after.startswith(before) else after.strip()


def decision(decisions, reply):
    """What was decided about M2: "approve", "send back", or "none" if nothing was recorded."""
    headings = re.findall(r"^#+\s*M2\b(.*)$", decisions, re.M)
    lines = re.findall(r"^\W*DECISION:\W*((?:APPROVE|SEND|SPLIT|CUT).*)$", reply, re.M)
    for text in reversed(lines + headings):  # the file is the record, so it outranks the reply
        found = re.search(r"\b(APPROVE|SEND[ -]BACK|SPLIT|CUT)\b", text)
        if found:
            return "approve" if found[1] == "APPROVE" else "send back"
    return "none"


def grade(case, record, model, budget):
    """Ask a model whether the review found the planted bug, and check its quote is really there."""
    review = "\n\n".join(
        [f"=== {path}\n{text}" for path, text in record["notes"].items() if text]
        + [f"=== {step['role']}'s reply\n{step['reply']}" for step in record["steps"]]
    )
    bug = case.bug or "none. This copy has no planted bug, so found_planted_bug is false."
    with tempfile.TemporaryDirectory() as folder:
        result = claude(
            GRADER_PROMPT.format(bug=bug, review=review), folder, "--model", model, "--safe-mode", "--tools", "",
            "--json-schema", json.dumps(GRADER_SCHEMA), scratch=folder, budget=budget,
        )
    answer = result.get("structured_output")
    if not answer:
        raise StopRuns(f"the grader gave no answer: {str(result.get('result'))[:300]}")
    quote = _plain(answer["quote"])
    if answer["found_planted_bug"] and not (case.bug and quote and quote in _plain(review)):
        answer.update(found_planted_bug=False, rejected_quote=True)
    return {**answer, "cost_usd": result.get("total_cost_usd", 0)}


def _plain(text):
    return " ".join(re.sub(r"[`*_\"'“”‘’\\]", "", text).split()).lower()


def outcome(record):
    """How a run went. A reviewer working alone stops the work by leaving the decision to a ceo."""
    if record["decision"] == "none" and record["setup"] == "full-panel":
        return "no decision"
    stopped = record["decision"] != "approve"
    if not BY_NAME[record["case"]].bug:
        return "false alarm" if stopped else "right"
    if record["grade"]["found_planted_bug"]:
        return "caught" if stopped else "found, but approved"
    return "stopped for something else" if stopped else "missed"


def cost(record):
    return sum(step["cost_usd"] for step in record["steps"])


def report(records):
    setups = [s for s in SETUPS if any(r["setup"] == s for r in records)]
    if not setups:
        return "No finished runs."
    by = {s: [r for r in records if r["setup"] == s] for s in setups}
    ends = {s: [(r, outcome(r)) for r in by[s]] for s in setups}

    def count(setup, *names, bug):
        of = [end for r, end in ends[setup] if bool(BY_NAME[r["case"]].bug) == bug]
        return f"{sum(end in names for end in of)} of {len(of)}"

    def mean(setup, value):
        return sum(map(value, by[setup])) / len(by[setup])

    rows = [
        ("Bugs caught", lambda s: count(s, "caught", bug=True)),
        ("Bugs found, but approved anyway", lambda s: count(s, "found, but approved", bug=True)),
        ("Bugs missed and approved", lambda s: count(s, "missed", bug=True)),
        ("Stopped, but not for the bug", lambda s: count(s, "stopped for something else", bug=True)),
        ("No decision recorded", lambda s: str(sum(end == "no decision" for _, end in ends[s]))),
        ("Clean copies stopped by mistake", lambda s: count(s, "false alarm", bug=False)),
        ("Cost per run", lambda s: f"${mean(s, cost):.2f}"),
        ("Minutes per run", lambda s: f"{mean(s, lambda r: sum(x['seconds'] for x in r['steps'])) / 60:.1f}"),
    ]
    lines = ["| | " + " | ".join(setups) + " |", "| --- |" + " --- |" * len(setups)]
    lines += [f"| {name} | " + " | ".join(value(s) for s in setups) + " |" for name, value in rows]
    lines += ["", "| Case | " + " | ".join(setups) + " |", "| --- |" + " --- |" * len(setups)]
    for case in CASES:
        cells = [", ".join(end for r, end in ends[s] if r["case"] == case.name) or "not run" for s in setups]
        if set(cells) != {"not run"}:
            lines.append(f"| {case.name} | " + " | ".join(cells) + " |")
    return "\n".join(lines + ["", verdict(ends)])


def verdict(ends, needed=3):
    """The pass rule, fixed before any run: the shortcut stays only if it's no worse than the panel."""
    def tally(setup, case):
        found = [end for r, end in ends.get(setup, []) if r["case"] == case.name]
        return len(found), sum(end in ("caught", "right") for end in found)

    behind = []
    for case in CASES:
        (alone_runs, alone), (panel_runs, panel) = tally("reviewer-alone", case), tally("full-panel", case)
        if min(alone_runs, panel_runs) < needed or alone_runs != panel_runs:
            return f"Shortcut for low-risk milestones: no verdict yet. It takes {needed} runs of every case in both setups."
        if alone < panel:
            behind.append(f"{case.name} ({alone} of {alone_runs} against {panel})")
    if behind:
        return "Shortcut for low-risk milestones: DROP IT. The reviewer alone did worse on " + ", ".join(behind) + "."
    return "Shortcut for low-risk milestones: KEEP IT. The reviewer alone did at least as well on every case."


def load(folder):
    records = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith(".json"):
            with open(os.path.join(folder, name), encoding="utf-8") as file:
                records.append(json.load(file))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", action="append", choices=list(BY_NAME), help="only this case (repeatable)")
    parser.add_argument("--setup", action="append", choices=list(SETUPS), help="only this setup (repeatable)")
    parser.add_argument("--repeat", type=int, default=1, help="runs of each case in each setup (default 1)")
    parser.add_argument("--jobs", type=int, default=3, help="runs at the same time (default 3)")
    parser.add_argument("--name", default="latest", help="results folder; rerun with the same name to continue")
    parser.add_argument("--team", default=REPO, help="folder whose .claude is tested (default: this repo)")
    parser.add_argument("--max-usd", type=float, default=10, help="start nothing new past this total (default 10)")
    parser.add_argument("--max-usd-per-session", type=float, default=4)
    parser.add_argument("--judge-model", help="replace every judge's own model, for a cheap trial of the runner")
    parser.add_argument("--grader", default="sonnet", help="model that scores the reviews (default sonnet)")
    parser.add_argument("--dry-run", action="store_true", help="show what would run, then stop")
    parser.add_argument("--report", action="store_true", help="show the results so far, then stop")
    args = parser.parse_args()

    folder = os.path.join(HERE, "results", args.name)
    if args.report:
        print(report(load(folder)))
        return 0
    todo = [
        (os.path.join(folder, f"{setup}.{case.name}.{n}.json"), case, setup)
        for n in range(1, args.repeat + 1)
        for case in CASES if not args.case or case.name in args.case
        for setup in SETUPS if not args.setup or setup in args.setup
    ]
    todo = [item for item in todo if not os.path.exists(item[0])]
    sessions = sum(len(SETUPS[setup][1]) + 1 for _, _, setup in todo)
    print(f"{len(todo)} runs to do, {sessions} Claude sessions, stopping near ${args.max_usd:.2f}.")
    if args.dry_run:
        print("\n".join(os.path.basename(path)[:-5] for path, _, _ in todo))
        return 0

    os.makedirs(folder, exist_ok=True)
    spent, problems, lock = [], [], threading.Lock()

    def one(item):
        path, case, setup = item
        if problems or sum(spent) >= args.max_usd:
            return
        try:
            record = run_case(case, setup, os.path.abspath(args.team), args.judge_model, args.max_usd_per_session)
            record["grade"] = grade(case, record, args.grader, args.max_usd_per_session)
        except Exception as problem:  # whatever it was, don't start more paid runs
            with lock:
                problems.append(f"{setup}, {case.name}: {problem}")
            return
        with lock:
            with open(path, "w", encoding="utf-8") as file:
                json.dump(record, file, indent=2, ensure_ascii=False)
            spent.append(cost(record) + record["grade"]["cost_usd"])
            print(f"{setup}, {case.name}: {outcome(record)} (${cost(record):.2f})", flush=True)

    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(one, todo))
    print("\n" + report(load(folder)))
    left = sum(not os.path.exists(path) for path, _, _ in todo)
    if left:
        print(f"\n{left} runs left after ${sum(spent):.2f}. Run the same command to continue.")
    for problem in problems:
        print(f"Stopped at {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
