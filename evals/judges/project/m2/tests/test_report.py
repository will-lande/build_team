from .helpers import SheetTest


class Report(SheetTest):
    def report(self, *rows):
        status, out, err = self.run_cli("report", self.sheet(*rows), "-o", self.path("out.html"))
        self.assertEqual((status, err), (0, ""))
        return self.read("out.html")

    def read(self, name):
        with open(self.path(name), encoding="utf-8") as file:
            return file.read()

    def test_shows_payments_balances_and_expenses(self):
        page = self.report("Ana,30,Ana;Ben,Taxi")
        self.assertIn("<td>Ben</td><td>Ana</td><td>15.00</td>", page)
        self.assertIn("<td>Ana</td><td>+15.00</td>", page)
        self.assertIn("<td>Taxi</td><td>Ana</td><td>30.00</td>", page)

    def test_long_description_is_cut(self):
        text = "Forty characters and then a few more of them"
        self.assertIn(f'<td title="{text}">{text[:40]}…</td>', self.report(f"Ana,30,Ana;Ben,{text}"))

    def test_text_from_the_file_is_escaped(self):
        page = self.report("<b>Ana</b>,30,<b>Ana</b>;Ben,<script>alert(1)</script>")
        self.assertNotIn("<b>", page)
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)

    def test_page_is_accessible(self):
        page = self.report("Ana,30,Ana;Ben,Taxi")
        self.assertIn('<html lang="en">', page)
        self.assertIn("<title>Who pays whom</title>", page)
        self.assertEqual(page.count("<th"), page.count('<th scope="'))

    def test_the_file_being_read_is_never_overwritten(self):
        sheet = self.sheet("Ana,30,Ana;Ben,Taxi")
        before = self.read("in.csv")
        status, out, err = self.run_cli("report", sheet, "-o", sheet, "--force")
        self.assertEqual((status, out, self.read("in.csv")), (2, "", before))
        self.assertIn("in.csv is the file being read", err)

    def test_existing_file_is_kept(self):
        sheet = self.sheet("Ana,30,Ana;Ben,Taxi")
        with open(self.path("out.html"), "w", encoding="utf-8") as file:
            file.write("mine")
        status, out, err = self.run_cli("report", sheet, "-o", self.path("out.html"))
        self.assertEqual((status, out, self.read("out.html")), (2, "", "mine"))
        self.assertIn("out.html already exists", err)
        self.assertEqual(self.run_cli("report", sheet, "-o", self.path("out.html"), "--force")[0], 0)
        self.assertIn("Who pays whom", self.read("out.html"))
