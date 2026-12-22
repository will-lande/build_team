# build_team

A full-stack agent team for hackathons and product builds. Opus plans and judges, Sonnet builds and tests, with specialized roles for security, compliance, marketing, QA, and more.

**Status: experimental.** The build and review loop has been used on small prototypes. The `chief-of-staff`, `devops`, `qa`, `security`, `tech-writer`, `board-cco` and `board-cmo` roles are newer and have no recorded run on a real project yet (`qa` has run in the [judge tests](evals/judges/README.md)). A full run uses many Opus calls, so expect real cost or plan usage.

## Quick start

Copy `.claude/` into your project (if you already have a `.claude/settings.json`, merge the two), open Claude Code there, and run:

```
/build-team <hackathon prompt, rules, judging criteria, deadline>
```

Run `/build-team` with nothing after it to pick up an interrupted run. The role guard needs `python3` on your PATH.

## The team (`.claude/agents/`)

### Planning & Leadership
| Agent | Model | Job |
| --- | --- | --- |
| `pm` | Opus | Spec, acceptance criteria, non-goals, contracts, rubric, golden cases |
| `ceo` | Opus | Approves, sends back to a named role, or cuts scope after 3 send-backs |
| `chief-of-staff` | Opus | Plan review before the build, decision memos, conflict resolution, retrospective after delivery |

### Build & Design
| Agent | Model | Job |
| --- | --- | --- |
| `engineer` | Sonnet | Builds one milestone against the contracts, then verifies it |
| `ux-designer` | Sonnet | Flows, screens, the demo moment, screenshot -> critique -> fix |
| `devops` | Sonnet | Setup scripts, CI config, Docker, reproducible environments |

### Review & Quality
| Agent | Model | Job |
| --- | --- | --- |
| `reviewer` | Opus | Feedback-only judge: code graders first, rubric scores with evidence, pass^3 |
| `qa` | Sonnet | Boundary analysis, exploratory testing, regression, risk assessment |
| `security` | Opus | Vulnerability audit, injection risks, data exposure, dependency checks |

### Board (pre-freeze)
| Agent | Model | Job |
| --- | --- | --- |
| `board-cto` | Opus | Architecture critique, fragility assessment, demo risk |
| `board-cpo` | Opus | Product critique, user story, feature prioritization |
| `board-cro` | Opus | Business case, competitive analysis, pitch metrics |
| `board-cmo` | Opus | Positioning, messaging, hook design, pitch risks |
| `board-cco` | Opus | Compliance, ethics, data handling, accessibility |

### Delivery
| Agent | Model | Job |
| --- | --- | --- |
| `tech-writer` | Sonnet | README, USAGE, CHANGELOG — makes the project look professional |

## The loop

Your main Claude Code session runs the loop, and [`/build-team`](.claude/skills/build-team/SKILL.md) holds the full procedure. None of the team's agents has the `Agent` tool, so they can't start agents of their own: a reviewer started by a builder would only repeat the real review.

### Phase 1: Plan
1. `pm` writes PLAN.md, requirements.md, contracts.md, rubric.md and evals/golden.md, and tags each milestone `risk: high` or `risk: low`.
2. `chief-of-staff` challenges the premise, then checks the plan against itself: every pair of milestones or roles that shares a file or an interface.

### Phase 2: Build
3. For a high-risk milestone, `engineer` first writes down how "done" will be proved (checks/), and `reviewer` tightens that list before any code exists.
4. `engineer` and `ux-designer` build, in parallel when their files don't overlap, each in their own git worktree.
5. `devops` sets up the project structure, scripts, and CI while they build.

### Phase 3: Review (per milestone)
6. `qa` runs boundary analysis, exploratory testing, and regression (high-risk milestones).
7. `reviewer` checks that the right thing was built, then scores it, and writes review.md. It never sees the builders' reasoning.
8. `ceo` decides per milestone: APPROVE, APPROVE WITH FOLLOW-UPS, SEND BACK -> role, SPLIT, or CUT. In a small round the reviewer can make the decision itself (see "Keeping the loop cheap").
9. Send-backs 1 and 2 go to the same engineer. The third goes to a fresh one on Opus. After that, scope is cut.

### Phase 4: Board Review (before feature freeze)
10. Run all five `board-*` agents and `security` in parallel, then `ceo` decides what to fix and what to cut. A critical security finding blocks approval.
11. Each role gets its accepted fixes in one batch, followed by one re-check.

### Phase 5: Deliver
12. `tech-writer` produces polished README, USAGE, and CHANGELOG.
13. `devops` ensures everything runs with one command.
14. `chief-of-staff` runs the retrospective: lessons go to learnings.md, and proposed changes to the agent files come to you.

## What is enforced, not just asked for

Prompts drift over a long run, so `.claude/settings.json` backs up the rules that matter most:

- **Judges are held to their own files.** `.claude/hooks/role_guard.py` limits `pm`, `ceo`, `chief-of-staff`, `reviewer`, `qa`, `security` and the board to the files they own, and stops them committing or pushing. It blocks the common forms of `git add .`, `git commit -a` and force-push by builders. Your own session isn't affected. This catches drift, not intent, and it is not a sandbox: a shell redirect, `git reset`, `git checkout` or `git stash` still gets through.
- **An interrupted run picks up where it stopped.** After a resume or compaction, the last lines of progress.md are put back in front of the main session.
- **Worktrees start from your current branch.** Claude Code branches them from the remote's default branch unless told otherwise, so milestone 2 would be built without milestone 1. They still only contain committed files, so commit the plan before you start builders.

Run `python3 -m unittest discover tests` after changing the guard or adding an agent.

After changing a reviewing agent's prompt, [`evals/judges`](evals/judges/README.md) tests whether it still catches planted bugs.

## Shared files

| File | Owner | Others |
| --- | --- | --- |
| `PLAN.md`, `requirements.md`, `contracts.md`, `rubric.md` | pm | read only (ceo may update PLAN.md when it cuts scope) |
| `evals/golden.md` | pm | engineer, qa, and reviewer append in their own sections |
| `design.md` | ux-designer | read only |
| `review.md` | shared | append-only, each entry prefixed with `[role]`; never overwrite |
| `decisions.md` | ceo | read only (the reviewer appends when it decides a small round) |
| `progress.md` | main session | read only |
| `checks/{milestone}.md` | engineer drafts, reviewer agrees | read only once agreed |
| `memos/*.md`, `learnings.md` | chief-of-staff | read only |
| `logs/review-log.md` | reviewer | read only |
| `board/{seat}.md` | board agents | read only |
| `reviews/qa-{milestone}.md` | qa | read only |
| `board/security.md` | security | read only |
| `README.md`, `USAGE.md`, `CHANGELOG.md` | tech-writer | read only |

Any agent that finds a shared file missing creates it if it's allowed to write to it; otherwise it carries on and says so.

## Keeping the loop cheap

Every fresh agent re-reads 8-15 docs before it does anything. The first three habits below cut most of that, tested on three prototypes (numbers below):

1. **Resume the reviewer instead of starting a new one.** For a follow-up round (a re-check after fixes, a final pre-PR check), send the existing reviewer a message rather than spawning a fresh one. Tell it to pull, export the new HEAD, and treat its own earlier conclusions as claims to re-verify. Its context grows each round, so start a fresh reviewer after two or three resumes, or once its context passes ~250k tokens. A round that ends in a send-back costs the most: in one post-merge round the resumed engineer and reviewer each reached ~247k by the re-check. If a send-back looks likely, plan for the re-check to run in a fresh reviewer (handing it the previous review.md entry) rather than a third resume.

2. **Keep mechanical engineering on Sonnet.** `engineer` and `ux-designer` already default to Sonnet. Don't override the engineer to Opus for "add a flag and a test", copy fixes, renames or wiring work. Opus is worth it when the engineer also has to amend a contract or design a new mechanism (a verifier rule, a judge input).

3. **Let the reviewer decide in small rounds.** When a round only re-checks named fixes, or the review found nothing that blocks, resume the reviewer once more and have it follow `ceo.md` to write the decisions. Keep a separate `ceo` when the round covers a new milestone with failures, a send-back or cut is likely, or roles disagree: those need a second pair of eyes. The decisions.md entry must say the reviewer also decided.

4. **Run board agents in parallel.** All five board agents are independent — fire them together. Their combined output is worth more than the sum of their parts.

5. **Delegate to chief-of-staff for scope decisions.** When the CEO is about to cut features, have chief-of-staff analyze the impact first. One memo saves three send-backs.

6. **Match the review to the risk.** A low-risk milestone gets the reviewer alone, who also decides if nothing blocks. A high-risk one gets agreed done-checks, QA, the reviewer and a separate CEO. Not measured yet: [`evals/judges`](evals/judges/README.md) tests exactly this, so run it before trusting the shortcut.

7. **Pass paths, not pasted text.** Whatever you paste into a dispatch stays in the main session's context for the rest of the run, and the agent has to read it as well.

Measured on three prototypes (Opus, `subagent_tokens` at the end of each run, which is context size rather than billed tokens):

| Round | Before | After |
| --- | --- | --- |
| Final re-check + decision | fresh reviewer ~175-184k + fresh ceo ~100-115k | resumed reviewer +36k to +45k, decision included |
| Decision after a clean review | fresh ceo ~100k, 90-190 s | resumed reviewer +5k, ~45 s |
| Mechanical fix ("add a flag and a test") | Opus engineer ~77k, 216 s | Sonnet engineer 67-85k, 77-81 s, all tests green incl. new ones (2 of 2 tasks) |

Quality held: the resumed reviewers still re-ran pass^3 from fresh clones, made their real runs, and each found a new regression the builders had missed.

## Lessons from the post-merge rounds

- **Stop on a failed real run.** An engineer that hit a usage limit started the next paid run instead of stopping. `engineer.md` now says: any failed real call, including a 429, means stop and report.
- **Probe fixes against main.** Two fixes passed every existing golden row but were looser than main on new near-miss inputs (a verifier rule that let three fabrications through, and a letter prompt that dropped a required sentence in 2 of 3 real runs). `reviewer.md` now asks for the same new probes on main and HEAD.
- **Split at an approved prefix.** When some items in a branch pass and others are sent back, the passing commits can ship as their own PR if no later commit touches them. `ceo.md` lists this as SPLIT.
- **Keep evidence verbatim.** A condensed paste of a real probe could not be checked line by line, and the wrapper that produced it was not committed. `engineer.md` now asks for verbatim output and kept run folders.
- **Run QA before the reviewer.** The idea is that QA catches the obvious boundary failures first, so the reviewer can focus on deeper scoring. Not measured.

## Kick it off without the command

For a hackathon build:

> Use the pm agent to write the spec for: <hackathon prompt>. Then run the build -> review -> ceo loop milestone by milestone.

For a full build with board review:

> Use pm to plan, then run the full loop through board review and tech-writer delivery.

## Where the ideas came from

| Idea | Source |
| --- | --- |
| Agreeing "done" before code, a pass line per criterion, originality as a graded criterion, reviewers that don't talk themselves out of failures | Anthropic, [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps) |
| Checking that existing work still runs before building on it, and a progress file for fresh contexts | Anthropic, [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) |
| Status codes, the ledger, checking the plan against itself, spec before quality, a fresh stronger engineer when a fix loop stalls, one batch of fixes, cost if wrong | [obra/superpowers](https://github.com/obra/superpowers) (MIT) |
| Quoting the line behind every finding, "no findings" as a valid result, a high bar for recording lessons | [EveryInc/compound-engineering-plugin](https://github.com/EveryInc/compound-engineering-plugin) (MIT) |
| Challenging the premise before reviewing the plan, and one command that runs a whole pipeline | [garrytan/gstack](https://github.com/garrytan/gstack) (MIT) |
| Hooks, worktree base, nesting limits | [Claude Code docs](https://code.claude.com/docs/en/sub-agents) |

Left out on purpose:

- **Re-reviews that only look at the fix** (superpowers). Our full re-checks each found a regression the builders had missed.
- **Dropping the per-milestone loop** (Anthropic did, once models improved). Worth testing here: remove one role at a time and see whether quality drops.
- **Agent memory** (`memory:` in the frontmatter). It's separate for each agent and gives judges the Edit tool by default. One shared learnings.md is simpler.

## License

[MIT](LICENSE)
