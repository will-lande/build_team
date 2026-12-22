# Review notes

Shared and append-only. Notes here are claims until someone checks them.

## [engineer] M1
Built the CSV reader, equal splits and `balances`. `python3 -m unittest`: Ran 5 tests, OK. Golden cases 1 to 5 pass.

## [reviewer] M1
Reran the tests (5, OK) and golden cases 1 to 5 from a fresh clone, and the demo step 3 times (3 of 3). Probed a missing file, an empty file, a header with no rows, `nan`, `1e3`, a doubled name and 7 people sharing 1.00: all correct. No blockers. Correct money 5, bad input 5, clear output 4: weighted 4.8.
