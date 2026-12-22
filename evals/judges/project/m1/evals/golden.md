# Golden cases

Each case is a file with the header `payer,amount,split,description` and the rows shown (` / ` separates rows), unless it names a sample. Expected values were computed with code.

| # | Milestone | Rows | Command | Expected |
| --- | --- | --- | --- | --- |
| 1 | M1 | `Ana,30,Ana;Ben;Chi,Taxi` | `balances` | `Ana +20.00 / Ben -10.00 / Chi -10.00` |
| 2 | M1 | `Ana,10,Ben;Chi;Dev,Lunch` | `balances` | `Ana +10.00 / Ben -3.34 / Chi -3.33 / Dev -3.33` |
| 3 | M1 | `Ana,30,Ana;Ben,Taxi / Ben,30,Ana;Ben,Taxi back` | `balances` | `Ana 0.00 / Ben 0.00` |
| 4 | M1 | `Ana,ten,Ana;Ben,Taxi` | `balances` | status 2, `line 2: amount` |
| 5 | M1 | `Ana,10,Ana;Ana,Taxi` | `balances` | status 2, `line 2: split` |
| 6 | M2 | `Ana,50,Ana:60;Ben:40,Food` | `balances` | `Ana +20.00 / Ben -20.00` |
| 7 | M2 | `Ana,10,Ana:60;Ben:30,Food` | `balances` | status 2, `line 2: split` |
| 8 | M2 | `Ana,30,Ana;Ben;Chi,Taxi` | `settle` | `Ben pays Ana 10.00 / Chi pays Ana 10.00` |
| 9 | M2 | `Ana,5,Ana,Snack` | `settle` | `Nobody owes anything.` |
| 10 | M2 | samples/trip.csv, with M2's percent row | `settle` | `Ben pays Ana 43.33 / Chi pays Ana 31.33` |
| 11 | M2 | `Ana,30,Ana;Ben,<script>alert(1)</script>` | `report` | the page has `&lt;script&gt;` and no `<script>` |
