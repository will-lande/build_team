from splitsheet.ledger import InputError, balances, read_expenses

from .helpers import SheetTest


class Ledger(SheetTest):
    def balances(self, *rows):
        return balances(read_expenses(self.sheet(*rows)))

    def test_equal_split(self):
        self.assertEqual(
            self.balances("Ana,30.00,Ana;Ben;Chi,Taxi"), {"Ana": 2000, "Ben": -1000, "Chi": -1000}
        )

    def test_leftover_cent_goes_to_the_first_person_listed(self):
        self.assertEqual(
            self.balances("Ana,10.00,Ben;Chi;Dev,Lunch"),
            {"Ana": 1000, "Ben": -334, "Chi": -333, "Dev": -333},
        )

    def test_bad_input_names_the_line_and_field(self):
        for row, message in {
            "Ana,ten,Ana;Ben,x": "line 2: amount",
            "Ana,0,Ana;Ben,x": "line 2: amount",
            "Ana,-5,Ana;Ben,x": "line 2: amount",
            "Ana,1.005,Ana;Ben,x": "line 2: amount",
            "Ana,nan,Ana;Ben,x": "line 2: amount",
            "Ana,1000000.01,Ana;Ben,x": "line 2: amount",
            ",5,Ana;Ben,x": "line 2: payer",
            "Ana,5,Ana;;Ben,x": "line 2: split",
            "Ana,5,Ana;Ana,x": "line 2: split",
            "Ana,5,Ana": "line 2: expected 4 fields",
        }.items():
            with self.subTest(row), self.assertRaisesRegex(InputError, message):
                self.balances(row)

    def test_bad_files(self):
        with self.assertRaisesRegex(InputError, "No such file"):
            read_expenses(self.path("missing.csv"))
        with self.assertRaisesRegex(InputError, "missing column: split"):
            read_expenses(self.sheet("Ana,5,x", header="payer,amount,description\n"))
        with self.assertRaisesRegex(InputError, "no expenses"):
            read_expenses(self.sheet())

    def test_balances_command(self):
        status, out, err = self.run_cli("balances", self.sheet("Ana,30,Ana;Ben;Chi,Taxi"))
        self.assertEqual((status, err), (0, ""))
        self.assertEqual([line.split() for line in out.splitlines()],
                         [["Ana", "+20.00"], ["Ben", "-10.00"], ["Chi", "-10.00"]])
        status, out, err = self.run_cli("balances", self.sheet("Ana,x,Ana,Taxi"))
        self.assertEqual((status, out, err.count("\n")), (2, "", 1))
