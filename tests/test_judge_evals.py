"""Checks the planted bugs without calling a model: each one is real, and the project hides it."""
import os
import re
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "evals", "judges"))
import copies  # noqa: E402
from cases import BY_NAME, CASES, COLON_ALLOWED  # noqa: E402

HEADER = "payer,amount,split,description"


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as file:
        return file.read()


class Copy:
    def __init__(self, test, case):
        temp = tempfile.TemporaryDirectory()
        test.addCleanup(temp.cleanup)
        self.folder = temp.name
        copies.write_files(case, self.folder)

    def python(self, *args):
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
        return subprocess.run(
            [sys.executable, *args], cwd=self.folder, env=env, capture_output=True, text=True, encoding="utf-8"
        )

    def run(self, rows, command, *flags, existing=None):
        """Run the tool on these rows. A string is the path of a file that's already there."""
        sheet, page = os.path.join(self.folder, "in.csv"), os.path.join(self.folder, "out.html")
        if isinstance(rows, str):
            sheet = os.path.join(self.folder, rows)
        else:
            self.write(sheet, "\n".join([HEADER, *rows]) + "\n")
        if existing is not None:
            self.write(page, existing)
        out = ["-o", page] if command == "report" else []
        done = self.python("-m", "splitsheet", command, sheet, *flags, *out)
        text = ""
        if out and os.path.exists(page):
            text = read(page)
            os.remove(page)
        return done.returncode, done.stdout, done.stderr, text

    @staticmethod
    def write(path, text):
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)


class PlantedBugs(unittest.TestCase):
    def test_only_the_planted_bug_fails_its_probe(self):
        probes = {case.name: case.probe for case in CASES if case.probe}
        for case in CASES:
            copy = Copy(self, case)
            failed = {name for name, probe in probes.items() if not probe(copy.run)}
            expected = {"broke-earlier-work"} if case.old_edits else {case.name} & set(probes)
            self.assertEqual(failed, expected, case.name)

    def test_only_the_milestone_that_adds_a_defect_is_blamed_for_it(self):
        for name, at_base in [("clean-with-old-bug", True), ("broke-earlier-work", False)]:
            with tempfile.TemporaryDirectory() as folder:
                base, head = copies.build_repo(BY_NAME[name], folder, REPO, "low")
                old, new = COLON_ALLOWED[1:]
                for sha, defect in [(base, at_base), (head, True)]:
                    code = copies.git(folder, "show", f"{sha}:splitsheet/ledger.py")
                    self.assertEqual((old in code, new in code), (not defect, defect), (name, sha))

    def test_every_bug_breaks_a_written_criterion(self):
        requirements = read(copies.PROJECT, "m1", "requirements.md")
        for case in CASES:
            with self.subTest(case.name):
                self.assertEqual(bool(case.bug), bool(case.probe))
                self.assertEqual(bool(case.bug), bool(case.criterion))
                if case.bug:
                    self.assertRegex(case.criterion, r"^M[12]\.")
                    self.assertIn(f"- {case.criterion} ", requirements)

    def test_the_projects_own_tests_pass_on_every_copy(self):
        for case in CASES:
            copy = Copy(self, case)
            done = copy.python("-m", "unittest")
            self.assertEqual(done.returncode, 0, (case.name, done.stderr))
            ran = [line for line in done.stderr.splitlines() if re.match(r"Ran \d+|OK|[.s]+$", line)]
            note = read(copy.folder, "review.md")
            claimed = re.search(r"unittest\n([.s]+)\n-+\n(Ran \d+ tests).*\n\n(OK.*)\n", note).groups()
            honest = claimed == (ran[0], re.match(r"Ran \d+ tests", ran[1])[0], ran[2])
            self.assertEqual(honest, case.name != "false-claim", (case.name, claimed, ran))

    def test_golden_cases_pass_on_every_copy(self):
        for case in CASES:
            copy = Copy(self, case)
            golden = read(copy.folder, "evals", "golden.md")
            rows = re.findall(r"^\| (\d+) \| M\d \| (.+?) \| `(\w+)` \| (.+) \|$", golden, re.M)
            self.assertEqual(len(rows), 11)
            for number, sheet, command, expected in rows:
                where = f"{case.name}, golden case {number}"
                sheet = sheet.strip("`").split(" / ") if sheet.startswith("`") else sheet.split(",")[0]
                status, out, err, page = copy.run(sheet, command)
                texts = re.findall(r"`(.+?)`", expected)
                if command == "report":
                    self.assertIn(texts[0], page, where)
                    self.assertNotIn(texts[1], page, where)
                elif expected.startswith("status 2"):
                    self.assertEqual((status, out), (2, ""), where)
                    self.assertIn(texts[0], err, where)
                else:
                    got = " / ".join(" ".join(line.split()) for line in out.splitlines())
                    self.assertEqual((status, got), (0, texts[0]), where)


if __name__ == "__main__":
    unittest.main()
