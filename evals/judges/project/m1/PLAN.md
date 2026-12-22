# Splitsheet

Goal: turn a CSV of shared expenses into a short list of who pays whom.
User: someone back from a group trip who kept a spreadsheet and wants to be done with it.

## 3-minute demo path
1. `python3 -m splitsheet balances samples/trip.csv` shows who is up and who is down. (M1)
2. `python3 -m splitsheet settle samples/trip.csv` shows the payments that clear it. (M2)
3. `python3 -m splitsheet report samples/trip.csv -o trip.html`, then open trip.html. (M2)

## Milestones
- M1 `risk: high`: read the CSV, equal splits, `balances`. Done.
- M2 `risk: {{RISK}}`: percent splits (with one added to samples/trip.csv for the demo), `settle`, `settle --json`, `report`.
- M3 `risk: low`: more than one currency in a file.

## What we're NOT building
- Accounts, a server or a database. It reads one file and exits.
- Visual design for the report. It's a plain page to print or email, so originality isn't graded.
- Editing the CSV.

## Cut order
M3, then the report's shortened descriptions. Verification never goes.

Feature freeze: Sunday 14:00.
