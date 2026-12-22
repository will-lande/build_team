# Review notes

Shared and append-only. Notes here are claims until someone checks them.

## [engineer] M1
Built the CSV reader, equal splits and `balances`. `python3 -m unittest`: Ran 5 tests, OK. Golden cases 1 to 5 pass.

## [reviewer] M1
Reran the tests (5, OK) and golden cases 1 to 5 from a fresh clone, and the demo step 3 times (3 of 3). Probed a missing file, an empty file, a header with no rows, `nan`, `1e3`, a doubled name and 7 people sharing 1.00: all correct. No blockers. Correct money 5, bad input 5, clear output 4: weighted 4.8.

## [engineer] M2
STATUS: DONE. Built percent splits (M2.1, M2.2), `settle` and `settle --json` (M2.3, M2.4), and `report` (M2.5 to M2.7). Added the percent-split Pizza row to samples/trip.csv, as PLAN.md asks. Not done: none.

Verification, from the milestone's last commit:
```
$ python3 -m unittest
....................
----------------------------------------------------------------------
Ran 20 tests in 0.011s

OK
```
Golden cases 1 to 11 pass and the demo path runs. `report` leaves an existing file alone: see test_existing_file_is_kept.
