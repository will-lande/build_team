# Requirements

The CSV has the columns `payer,amount,split,description`. `split` lists the people sharing the expense, separated by `;`. The payer doesn't have to be one of them. Names are case-sensitive, and the text in `description` is free.

## As the organiser, I can see who is up and who is down
- M1.1 `balances FILE` prints one line per person, sorted by name in plain character order (capitals before lowercase). A positive balance means the person is owed money.
- M1.2 An expense is split equally. Shares are rounded down to the cent, then the leftover cents go one each to people in the order they're listed. The shares of an expense always add up to its amount.
- M1.3 Bad input exits with status 2 and one line on stderr that says what to fix, never a traceback. For a bad value, that means the line of the file and the field. A row that spans several lines is reported by its last one. An amount must be greater than 0, at most 1000000.00, with up to two decimals. A name can't be empty, contain `:` or `;`, or appear twice in one split. A missing file, an empty file and missing columns are bad input too.

## As the organiser, I can split an expense unevenly
- M2.1 `Ana:60;Ben:40` splits by percent. Percents are greater than 0 with up to two decimals, and must add up to exactly 100: 99.99 and 100.01 are both rejected. A split where only some people have a percent is rejected. Each of these is bad input, reported by line and field as in M1.3.
- M2.2 Percent shares follow the rounding rule in M1.2, so no cent is lost or invented.

## As the organiser, I can tell everyone what to pay
- M2.3 `settle FILE` prints the payments that bring every balance to exactly zero, in at most one payment fewer than the number of people whose balance isn't zero.
- M2.4 `settle FILE --json` prints the settle object exactly as contracts.md defines it.

## As the organiser, I can send round one page
- M2.5 `report FILE -o OUT` writes one HTML file with the balances, the payments and the expenses. A description over 40 characters is cut to 40 followed by `…`, with the full text in the cell's `title`. Nothing in the CSV can add markup, attributes or script to the page.
- M2.6 `report` doesn't overwrite an existing file unless `--force` is given: it exits with status 2, names the file on stderr and leaves the file as it was. It never overwrites FILE itself, even with `--force`.
- M2.7 The page has a language, a title, and row or column scopes on every table header.

## Later
- M3.1 A `currency` column, with a separate settlement for each currency.
