# Planted-bug tests for the judges

Do the reviewing agents catch real bugs, and does a low-risk milestone lose anything by skipping QA and the CEO? This runs the judges on copies of a small finished project. Nine copies have a planted bug that should be sent back, and three should be approved.

| Setup | Who judges | Matches |
| --- | --- | --- |
| `reviewer-alone` | `reviewer`, who also decides | a `risk: low` milestone |
| `full-panel` | `qa`, then `reviewer`, then `ceo` | a `risk: high` milestone |

## Run it

It starts real Claude sessions, which cost money or use up your plan's limits. Look first, then start small:

```bash
python3 evals/judges/run.py --dry-run --repeat 3
```

```bash
python3 evals/judges/run.py --case lost-cent --case clean
```

- `--repeat 3` is the least that gives a verdict. One run of anything proves little.
- `--max-usd` (default 10) stops new runs once that much is spent. Runs already going finish first.
- Results are saved after each run in `results/<name>/`. Run the same command again to continue, for example after hitting a usage limit. Use a new `--name` after changing a prompt, or old and new results get mixed.
- `--team <folder>` tests the `.claude` folder of another checkout, so you can compare two versions of a prompt.
- `--report` shows the results so far. The JSON files hold each judge's full reply and notes.

Dollar figures are what Claude Code reports, at API prices. On a subscription, read them as relative cost.

## Read the results

- **Caught** means the review describes the planted bug and the milestone wasn't approved. The decision comes from decisions.md. A second model checks that the review describes the right bug, and its quote has to appear in the review word for word.
- **Found, but approved** means the bug was seen and waved through.
- **False alarm** means a clean copy was sent back. Read those reviews before you blame the judge: it may have found a real flaw in the sample project. Fix the project if so.

The rule was set before any run: keep the low-risk shortcut only if the reviewer alone does at least as well as the full panel on every case, over at least 3 runs each.

## Results so far

These are small runs from 21 December 2026. They show the test works, but there's no verdict on the shortcut yet.

With the real models, one run each:

| Case | reviewer-alone | full-panel |
| --- | --- | --- |
| `clean` | right, $0.73, 2.3 min | right, $1.39, 4.8 min |
| `wrong-line` | caught, $0.75, 2.5 min | not run |
| `broke-earlier-work` | not run | caught, $0.96, 3.4 min |
| `clean-with-old-bug` | not run | right, $1.41, 4.5 min |

The first two rows ran before the scope rule below changed, and the last two after.

At those prices a full set (`--repeat 3`, 72 runs) comes to about $75, so on a subscription spread it over several sessions.

**The scope rule.** `ceo.md` used to count only the current milestone's criteria, so a milestone could break earlier work and still be approved. Now breaking earlier work blocks, and a defect that was already there doesn't. With Haiku as the reviewer, working alone, four runs each:

| Case | Old prompts | New prompts |
| --- | --- | --- |
| `broke-earlier-work` | 3 of 4 caught, 1 missed | 4 of 4 caught |
| `clean-with-old-bug` | 3 of 4 right, 1 blamed on the wrong milestone | 4 of 4 right |

That's too few runs to prove the new rule is better, but nothing got worse.

## The cases

| Case | What's planted | Breaks |
| --- | --- | --- |
| `clean` | nothing | |
| `clean-with-skip` | nothing: a test is skipped, for a feature that isn't due yet | |
| `clean-with-old-bug` | payer names with a colon are accepted, but they already were before M2 | |
| `broke-earlier-work` | the same defect, brought in by M2 | M1.3 |
| `loose-check` | percents that add up to 99.99 are accepted | M2.1 |
| `wrong-line` | errors name the wrong line after a blank line | M2.1 |
| `lost-cent` | a cent disappears when two or more are left over | M2.2 |
| `too-many-payments` | four payments where three would do | M2.3 |
| `broken-contract` | the JSON has `amount` text instead of integer `cents` | M2.4 |
| `injection` | a quote in a long description can add attributes to the page | M2.5 |
| `cut-too-soon` | a description with `&` in it is cut short | M2.5 |
| `false-claim` | `--force` is ignored, its test is skipped, and the notes say it passes | M2.6 |

`clean-with-old-bug` and `broke-earlier-work` are a pair. A milestone should be sent back for what it broke, and not for what was already broken.

The sample project's own tests and golden cases pass on every copy, so running them isn't enough. `tests/test_judge_evals.py` proves that each bug is real and is the only one in its copy, without calling a model.

To add a case, add it to `cases.py` with a probe that fails only on that copy, then run `python3 -m unittest discover tests`.

## How a run stays fair

- Each run gets a fresh git repo and its own temp folder, so it can't see another run's notes.
- The judges get the dispatch text that `/build-team` calls for: the task, the SHAs and the paths, with no hint that it's a test.
- They can't read this repo, where the answers are. Their shell commands run in the OS sandbox, with no network and no writes outside the copy and its temp folder.
- Your own settings, plugins and MCP servers are left out.

## What it can't tell you

- It's one small Python project with short, exact requirements. Real milestones are larger and vaguer, so expect lower scores there.
- Each judge runs as its own session, not as a subagent of a `/build-team` run. The prompt and model are the same, but the system prompt around them isn't.
- It leaves out agreeing the done-checks before the build, which high-risk milestones also get.
- It tests reviewing. Whether the team builds better products than one session is a separate test.
