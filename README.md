# build_team

A full-stack agent team for hackathons and product builds. Opus plans and judges, Sonnet builds and tests, with specialized roles for security, compliance, marketing, QA, and more.

## The team (`.claude/agents/`)

### Planning & Leadership
| Agent | Model | Job |
| --- | --- | --- |
| `pm` | Opus | Spec, acceptance criteria, non-goals, contracts, rubric, golden cases |
| `ceo` | Opus | Approves, sends back to a named role, or cuts scope after 3 send-backs |
| `chief-of-staff` | Opus | Decision memos, scope analysis, conflict resolution, status reports |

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

Subagents can't spawn other subagents, so your main Claude Code session runs the loop:

### Phase 1: Plan
1. `pm` writes PLAN.md, requirements.md, contracts.md, rubric.md and evals/golden.md.
2. `chief-of-staff` reviews the plan for scope realism and flags risks.

### Phase 2: Build (parallel)
3. `engineer` and `ux-designer` build in parallel, each in their own git worktree.
4. `devops` sets up the project structure, scripts, and CI while they build.

### Phase 3: Review (per milestone)
5. `reviewer` scores the milestone and writes review.md. It never sees the builders' reasoning.
6. `qa` runs boundary analysis, exploratory testing, and regression.
7. `ceo` decides per milestone: APPROVE, APPROVE WITH FOLLOW-UPS, SEND BACK -> role, or CUT. Route the work and repeat (max 3 send-backs). In a small round the reviewer can make the decision itself (see "Keeping the loop cheap").

### Phase 4: Board Review (before feature freeze)
8. Run all five `board-*` agents in parallel, then `ceo` decides what to fix and what to cut.
9. `security` runs a vulnerability audit. Fix critical findings immediately.
10. `chief-of-staff` produces a final status report and decision memo.

### Phase 5: Deliver
11. `tech-writer` produces polished README, USAGE, and CHANGELOG.
12. `devops` ensures everything runs with one command.

## Shared files

| File | Owner | Others |
| --- | --- | --- |
| `PLAN.md`, `requirements.md`, `contracts.md`, `rubric.md` | pm | read only (ceo may update PLAN.md when it cuts scope) |
| `evals/golden.md` | pm | engineer, qa, and reviewer append in their own sections |
| `design.md` | ux-designer | read only |
| `review.md` | shared | append-only, each entry prefixed with `[role]`; never overwrite |
| `decisions.md` | ceo | read only |
| `logs/review-log.md` | reviewer | read only |
| `board/*.md` | board agents | read only |
| `reviews/qa-{milestone}.md` | qa | read only |
| `reviews/security.md` | security | read only |
| `README.md`, `USAGE.md`, `CHANGELOG.md` | tech-writer | read only |

Any agent that finds a shared file missing creates it if it's allowed to write to it; otherwise it carries on and says so.

## Keeping the loop cheap

Every fresh agent re-reads 8-15 docs before it does anything. Three habits cut most of that, tested on three prototypes (numbers below):

1. **Resume the reviewer instead of starting a new one.** For a follow-up round (a re-check after fixes, a final pre-PR check), send the existing reviewer a message rather than spawning a fresh one. Tell it to pull, export the new HEAD, and treat its own earlier conclusions as claims to re-verify. Its context grows each round, so start a fresh reviewer after two or three resumes, or once its context passes ~250k tokens. A round that ends in a send-back costs the most: in one post-merge round the resumed engineer and reviewer each reached ~247k by the re-check. If a send-back looks likely, plan for the re-check to run in a fresh reviewer (handing it the previous review.md entry) rather than a third resume.

2. **Keep mechanical engineering on Sonnet.** `engineer` and `ux-designer` already default to Sonnet. Don't override the engineer to Opus for "add a flag and a test", copy fixes, renames or wiring work. Opus is worth it when the engineer also has to amend a contract or design a new mechanism (a verifier rule, a judge input).

3. **Let the reviewer decide in small rounds.** When a round only re-checks named fixes, or the review found nothing that blocks, resume the reviewer once more and have it follow `ceo.md` to write the decisions. Keep a separate `ceo` when the round covers a new milestone with failures, a send-back or cut is likely, or roles disagree: those need a second pair of eyes. The decisions.md entry must say the reviewer also decided.

4. **Run board agents in parallel.** All five board agents are independent — fire them together. Their combined output is worth more than the sum of their parts.

5. **Delegate to chief-of-staff for scope decisions.** When the CEO is about to cut features, have chief-of-staff analyze the impact first. One memo saves three send-backs.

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
- **Run QA before the reviewer.** QA catches the obvious boundary failures first; the reviewer then focuses on deeper rubric scoring. This order saves Opus context.
- **Security finds the real problems.** A pre-freeze security audit on a prototype found an injection vector the reviewer missed. Make it a standard step.

## Kick it off

For a hackathon build:

> Use the pm agent to write the spec for: <hackathon prompt>. Then run the build -> review -> ceo loop milestone by milestone.

For a full build with board review:

> Use pm to plan, then run the full loop through board review and tech-writer delivery.
