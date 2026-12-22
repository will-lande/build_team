import json

from splitsheet.settle import settle

from .helpers import SheetTest


class Settle(SheetTest):
    def test_two_people_pay_one(self):
        self.assertEqual(
            settle({"Ana": 2000, "Ben": -1500, "Chi": -500}),
            [{"from": "Ben", "to": "Ana", "cents": 1500}, {"from": "Chi", "to": "Ana", "cents": 500}],
        )

    def test_one_person_pays_two(self):
        self.assertEqual(
            settle({"Ana": 700, "Ben": -1000, "Chi": 300}),
            [{"from": "Ben", "to": "Ana", "cents": 700}, {"from": "Ben", "to": "Chi", "cents": 300}],
        )

    def test_nothing_to_settle(self):
        self.assertEqual(settle({"Ana": 0}), [])
        self.assertEqual(self.run_cli("settle", self.sheet("Ana,5,Ana,x"))[1], "Nobody owes anything.\n")

    def test_settle_command(self):
        sheet = self.sheet("Ana,30,Ana;Ben,Taxi")
        self.assertEqual(self.run_cli("settle", sheet), (0, "Ben pays Ana 15.00\n", ""))

    def test_settle_json(self):
        status, out, _ = self.run_cli("settle", self.sheet("Ana,30,Ana;Ben,Taxi"), "--json")
        transfers = json.loads(out)["transfers"]
        self.assertEqual((status, len(transfers)), (0, 1))
        self.assertEqual((transfers[0]["from"], transfers[0]["to"]), ("Ben", "Ana"))
