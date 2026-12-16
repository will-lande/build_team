# claude-hackathon-agents

Starter agent team for a Claude Code hackathon: Opus plans, Sonnet builds, Opus judges.

## The team (`.claude/agents/`)

| Agent | Model | Job |
| --- | --- | --- |
| `pm` | Opus | Spec, acceptance criteria, non-goals, contracts, rubric, golden cases |
| `engineer` | Sonnet | Builds one milestone against the contracts, then verifies it |
| `ux-designer` | Sonnet | Flows, screens, the demo moment, screenshot -> critique -> fix |
| `reviewer` | Opus | Feedback-only judge: code graders first, rubric scores with evidence, pass^3 |
| `ceo` | Opus | Approves, sends back to a named role, or cuts scope after 3 send-backs |
| `board-cto` / `board-cpo` / `board-cro` | Opus | One-page critiques before the feature freeze |

## The loop

Subagents can't spawn other subagents, so your main Claude Code session runs the loop:

1. `pm` writes PLAN.md, requirements.md, contracts.md, rubric.md and evals/golden.md.
2. `engineer` and `ux-designer` build in parallel, each in its own git worktree.
3. `reviewer` scores the milestone and writes review.md. It never sees the builders' reasoning. Start a fresh reviewer for the first review; for later rounds on the same project, resume that same reviewer (see "Keeping the loop cheap").
4. `ceo` decides per milestone: APPROVE, APPROVE WITH FOLLOW-UPS, SEND BACK -> role, or CUT. Route the work and repeat (max 3 send-backs). In a small round the reviewer can make the decision itself (see below).
5. Before the freeze: run the three `board-*` agents, then `ceo` decides what to fix and what to cut.

## Keeping the loop cheap

Every fresh agent re-reads 8-10 docs (PROMPT, PLAN, requirements, contracts, rubric, golden, review.md, decisions.md...) before it does anything. Three habits cut most of that, tested on three prototypes (numbers below):

1. **Resume the reviewer instead of starting a new one.** For a follow-up round (a re-check after fixes, a final pre-PR check), send the existing reviewer a message rather than spawning a fresh one. Tell it to pull, export the new HEAD, and treat its own earlier conclusions as claims to re-verify. Its context grows each round, so start a fresh reviewer after two or three resumes, or once its context passes ~250k tokens. A round that ends in a send-back costs the most: in one post-merge round the resumed engineer and reviewer each reached ~247k by the re-check. If a send-back looks likely, plan for the re-check to run in a fresh reviewer (handing it the previous review.md entry) rather than a third resume.
2. **Keep mechanical engineering on Sonnet.** `engineer` and `ux-designer` already default to Sonnet. Don't override the engineer to Opus for "add a flag and a test", copy fixes, renames or wiring work. Opus is worth it when the engineer also has to amend a contract or design a new mechanism (a verifier rule, a judge input).
3. **Let the reviewer decide in small rounds.** When a round only re-checks named fixes, or the review found nothing that blocks, resume the reviewer once more and have it follow `ceo.md` to write the decisions. Keep a separate `ceo` when the round covers a new milestone with failures, a send-back or cut is likely, or roles disagree: those need a second pair of eyes. The decisions.md entry must say the reviewer also decided.

Measured on three prototypes (Opus, `subagent_tokens` at the end of each run, which is context size rather than billed tokens):

| Round | Before | After |
| --- | --- | --- |
| Final re-check + decision | fresh reviewer ~175-184k + fresh ceo ~100-115k | resumed reviewer +36k to +45k, decision included |
| Decision after a clean review | fresh ceo ~100k, 90-190 s | resumed reviewer +5k, ~45 s |
| Mechanical fix ("add a flag and a test") | Opus engineer ~77k, 216 s | Sonnet engineer 67-85k, 77-81 s, all tests green incl. new ones (2 of 2 tasks) |

Quality held: the resumed reviewers still re-ran pass^3 from fresh clones, made their real runs, and each found a new regression the builders had missed.

Lessons from the post-merge rounds (now in the role files):

- **Stop on a failed real run.** An engineer that hit a usage limit started the next paid run instead of stopping. `engineer.md` now says: any failed real call, including a 429, means stop and report.
- **Probe fixes against main.** Two fixes passed every existing golden row but were looser than main on new near-miss inputs (a verifier rule that let three fabrications through, and a letter prompt that dropped a required sentence in 2 of 3 real runs). `reviewer.md` now asks for the same new probes on main and HEAD.
- **Split at an approved prefix.** When some items in a branch pass and others are sent back, the passing commits can ship as their own PR if no later commit touches them. `ceo.md` lists this as SPLIT.
- **Keep evidence verbatim.** A condensed paste of a real probe could not be checked line by line, and the wrapper that produced it was not committed. `engineer.md` now asks for verbatim output and kept run folders.

Kick it off with:

> Use the pm agent to write the spec for: <hackathon prompt>. Then run the build -> review -> ceo loop milestone by milestone.

## Shared files

| File | Owner | Others |
| --- | --- | --- |
| `PLAN.md`, `requirements.md`, `contracts.md`, `rubric.md` | pm | read only (ceo may update PLAN.md when it cuts scope) |
| `evals/golden.md` | pm | engineer and reviewer append in their own sections |
| `design.md` | ux-designer | read only |
| `review.md` | shared | append-only, each entry prefixed with `[role]`; never overwrite |
| `decisions.md` | ceo | read only |
| `logs/review-log.md` | reviewer | read only |
| `board/*.md` | board agents | read only |

Any agent that finds a shared file missing creates it if it's allowed to write to it; otherwise it carries on and says so.

## Notes

- Set `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` so any helper agent without a model defaults to Sonnet.
- The reviewer and board agents have Bash only to run tests and the app. Their prompts forbid edits, but Bash can still write files, so check their diffs.
- Subagents can't ask you questions mid-run. When something's missing, they stop and report it.
- Every judge round is logged to `logs/review-log.md`, and every decision to `decisions.md`. Use them in the pitch.

## Tested

One full round (pm -> engineer + ux-designer in parallel -> reviewer -> ceo) on a sample prompt, a command-line bill splitter. The reviewer caught a crash the engineer missed and disproved a stale bug report with evidence. The agent files were then revised to fix the gaps each agent reported in its own instructions.
