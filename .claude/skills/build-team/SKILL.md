---
name: build-team
description: Run the build_team loop (plan, build, review, board, deliver) on a hackathon prompt or product idea, or pick up a run that was interrupted.
argument-hint: "[hackathon prompt, or nothing to resume]"
disable-model-invocation: true
---
Run the build_team loop. You are the main session: you route work, keep the ledger, and commit. The agents do the building and judging.

The request: $ARGUMENTS

## Start or resume

- If progress.md exists, this is a resume. Read it and `git log --oneline -20`, and trust them over your memory. Never re-dispatch work the ledger marks done. Continue from its `Next:` line.
- If there's no progress.md and the request above is empty, ask for the hackathon prompt, rules, judging criteria and deadline, then stop.
- Otherwise make sure you're in a git repo on a branch of its own, not main, and create progress.md:

```
# build_team ledger: <project>
Branch: <branch>   Freeze: <time from PLAN.md>
Next: <the one next step>

- <time> <milestone or phase>: <what happened>, commits <base>..<head>, agent <id>
```

Append a line after every dispatch that returns, every decision and every ruling of your own, and update `Next:` in the same edit. Your memory of the run won't survive compaction; this file will.

## Plan

1. `pm` writes the planning files.
2. `chief-of-staff` does a plan review. Send what it says must be fixed back to the same `pm`, once.
3. Commit the planning files. Builders in worktrees only see committed files.
4. Show the user the milestones with their risk tags, the non-goals and the plan review's premise challenge, in ten lines or fewer. Carry on without waiting unless the premise is in doubt.

## Build and review each milestone

Record the base SHA first: `git rev-parse HEAD`.

| | `risk: low` | `risk: high` |
| --- | --- | --- |
| Before building | nothing | `engineer` writes checks/<milestone>.md, `reviewer` agrees it, you commit it |
| Build | `engineer`, plus `ux-designer` if there's UI | same |
| Check | `reviewer` | `qa`, then `reviewer` |
| Decide | `reviewer`, if nothing blocks | `ceo` |

A low-risk milestone moves to the high-risk column as soon as its review finds a blocker. `devops` sets up scripts and CI alongside milestone 1.

Run builders in parallel only when contracts.md gives them separate files. Give each `isolation: worktree`, and merge their branches yourself before the review. If a merge conflicts, contracts.md was wrong: have the `pm` fix the ownership.

## Dispatching

- Send the task, the milestone, the base SHA, the worktree or branch, and the paths to read. Don't paste file contents or a summary of earlier milestones: the agent can read the files, and whatever you paste stays in your context too.
- Keep each agent's id in the ledger so you can resume it.
- Never tell a reviewer what to ignore or how serious something is. If you catch yourself writing "don't flag" or "at most minor", delete it. Let the finding come in, then let the `ceo` rule on it.
- Don't fix findings yourself. Your fixes would skip review.

## Handling what comes back

| Status | Do |
| --- | --- |
| DONE | Go to the check step |
| DONE_WITH_CONCERNS | Read the concerns. Settle doubts about correctness or scope before the review; log the rest |
| NEEDS_CONTEXT | Supply what's missing and resume the same agent |
| BLOCKED | Change something before retrying: more context, a stronger model, or a smaller task. If the plan is wrong, go to the `pm` |

An agent that stopped on a failed real (paid) call stays stopped until you decide whether to run it again.

## Send-backs (max 3 per milestone)

- 1 and 2: resume the same engineer with every finding for that role, word for word, in one message.
- 3: start a fresh engineer on Opus. Tell it earlier attempts failed, and point it at review.md and the diff. Whoever got stuck twice usually can't see the problem.
- After that: `ceo` cuts scope.

Every fix gets a re-check. Resume the reviewer, or start a fresh one with the last review.md entry if it's near 250k tokens.

## Board, then deliver

1. Before the freeze, run the five `board-*` agents and `security` in parallel. Then `ceo` decides what to fix and what to cut.
2. Collect every accepted fix into one list per role and dispatch it once. Then run one re-check.
3. `tech-writer` writes the docs, and `devops` confirms the project runs with one command from a fresh clone.
4. `chief-of-staff` runs the retrospective.

## Finish

Commit, then tell the user:
- what works, with the final pass^3 result, and what was cut
- every decision in decisions.md and every ruling of yours in progress.md, with its cost if wrong
- the agent-file changes the retrospective proposed. Don't apply them without a yes.

Stop and ask during the run only for something irreversible, a push or publish, spending the task didn't allow for, or a plan so broken that every next step is a guess.
