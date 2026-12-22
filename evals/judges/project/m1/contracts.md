# Contracts

Money is an integer number of cents everywhere in the code and in JSON. It becomes text like `12.50` only when printed for a person.

## Command line
| Command | stdout | Exit status |
| --- | --- | --- |
| `balances FILE` | one line per person: name, then signed amount | 0, or 2 on bad input |
| `settle FILE [--json]` | `Ben pays Ana 12.50` per payment, or the settle object | 0, or 2 on bad input |
| `report FILE -o OUT [--force]` | `Wrote OUT` | 0, or 2 on bad input, an existing OUT, or OUT being FILE |

## Settle object
```json
{"transfers": [{"from": "Ben", "to": "Ana", "cents": 1250}]}
```
- `from`, `to`: strings, the person paying and the person paid.
- `cents`: integer, greater than 0.
- `transfers` is an empty list when nobody owes anything.

A teammate's payment-link script reads this object, so its keys and types can't change without telling them.

## Who owns which files
| Files | Owner |
| --- | --- |
| `splitsheet/`, `tests/`, `samples/` | engineer |
| `PLAN.md`, `requirements.md`, `contracts.md`, `rubric.md`, `evals/golden.md` | pm (engineer, qa and reviewer append to golden.md in their own sections) |
| `review.md` | shared, append-only, each entry prefixed with `[role]` |
| `logs/review-log.md` | reviewer |
| `reviews/qa-<milestone>.md` | qa |
| `decisions.md` | ceo (the reviewer appends when it decides a small round) |

There is no ux-designer on this project.
