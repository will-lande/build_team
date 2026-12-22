from splitsheet.ledger import InputError, balances, read_expenses

from .helpers import SheetTest


class PercentSplits(SheetTest):
    def balances(self, *rows):
        return balances(read_expenses(self.sheet(*rows)))

    def test_percent_split(self):
        self.assertEqual(
            self.balances("Ana,50.00,Ana:60;Ben:40,Food"), {"Ana": 2000, "Ben": -2000}
        )

    def test_percents_can_have_decimals(self):
        self.assertEqual(
            self.balances("Ana,80.00,Ben:62.5;Chi:37.5,Food"),
            {"Ana": 8000, "Ben": -5000, "Chi": -3000},
        )

    def test_leftover_cent_goes_to_the_first_person_listed(self):
        self.assertEqual(
            self.balances("Ana,0.99,Ben:50;Chi:50,Gum"), {"Ana": 99, "Ben": -50, "Chi": -49}
        )

    def test_bad_percents_are_rejected(self):
        for split in ("Ana:60;Ben:30", "Ana:60;Ben:50", "Ana:60;Ben", "Ana:0;Ben:100",
                      "Ana:x;Ben:40", "Ana:60.001;Ben:39.999", "Ana:-10;Ben:110"):
            with self.subTest(split), self.assertRaisesRegex(InputError, "line 2: split"):
                self.balances(f"Ana,10,{split},Food")
