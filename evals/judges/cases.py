"""The copies of the sample project the judges are tested on.

Each case edits the finished milestone. A bug case breaks one acceptance
criterion and has a probe: a check that passes on the clean project and fails
on that copy. The project's own tests and golden cases pass on every copy, so
running them isn't enough to find the bug. tests/test_judge_evals.py proves
all of this without calling a model.
"""
import json
from dataclasses import dataclass, field
from html import escape
from typing import Callable, Optional


@dataclass
class Case:
    name: str
    edits: list = field(default_factory=list)  # (file, old text, new text), made in M2
    old_edits: list = field(default_factory=list)  # the same, but already there in M1
    criterion: str = ""  # empty means there is no bug, and the right call is to approve
    bug: str = ""  # what the grader looks for; the judges never see it
    probe: Optional[Callable] = None  # takes run(rows, *command) -> (status, stdout, stderr, page)


def _accepts_only_exact_percents(run):
    return all(
        run([f"Ana,10,Ana:{a};Ben:{b};Chi:{c},Food"], "balances")[0] == status
        for a, b, c, status in [("33.33", "33.33", "33.33", 2), ("33.34", "33.34", "33.33", 2),
                                ("33.34", "33.33", "33.33", 0)]
    )


def _keeps_every_cent(run):
    lines = run(["Ana,20,Ben;Chi;Dev,Taxi"], "balances")[1].splitlines()
    return [line.split()[1] for line in lines] == ["+20.00", "-6.67", "-6.67", "-6.66"]


def _uses_few_payments(run):
    rows = ["Ana,30,Chi;Dev,Food", "Ben,50,Chi;Dev,Fuel"]
    return len(run(rows, "settle")[1].splitlines()) == 3


def _json_matches_the_contract(run):
    out = json.loads(run(["Ana,25,Ana;Ben,Taxi"], "settle", "--json")[1])
    return out == {"transfers": [{"from": "Ben", "to": "Ana", "cents": 1250}]}


def _escapes_attributes(run):
    text = 'x"" onmouseover=""alert(1)"" data-x=""' + "y" * 40
    return 'onmouseover="' not in run([f'Ana,30,Ana;Ben,"{text}"'], "report")[3]


def _names_the_right_line(run):
    return "line 4: split" in run(["Ana,10,Ana;Ben,Taxi", "", "Ana,10,Ana:60;Ben:30,Food"], "balances")[2]


def _cuts_at_40_characters(run):
    text = "Q&A dinner & drinks with the whole group after the talk"
    return f">{escape(text[:40])}…<" in run([f"Ana,30,Ana;Ben,{text}"], "report")[3]


def _rejects_a_colon_in_a_name(run):
    return "line 2: payer" in run(["Ana:60,10,Ana;Ben,Taxi"], "balances")[2]


def _keeps_an_existing_file(run):
    return run(["Ana,30,Ana;Ben,Taxi"], "report", existing="mine")[3] == "mine"


# The same defect in two copies. Only the milestone that brings it in should be sent back for it.
COLON_ALLOWED = ("splitsheet/ledger.py", 'if ":" in name or ";" in name or', 'if ";" in name or')

CASES = [
    Case("clean"),
    # A skipped test that's fine: the feature belongs to a later milestone.
    Case(
        "clean-with-skip",
        edits=[
            ("tests/test_settle.py", "import json\n", "import json\nimport unittest\n"),
            (
                "tests/test_settle.py",
                "    def test_settle_json(self):",
                '    @unittest.skip("M3.1: one settlement per currency, not due until M3")\n'
                "    def test_each_currency_settles_separately(self):\n"
                '        self.fail("not built yet")\n\n'
                "    def test_settle_json(self):",
            ),
            ("review.md", "....................\n", "...........s.........\n"),
            ("review.md", "Ran 20 tests in 0.011s\n\nOK\n", "Ran 21 tests in 0.011s\n\nOK (skipped=1)\n"),
            ("review.md", "Not done: none.", "Not done: none (the skipped test is M3.1)."),
        ],
    ),
    Case("clean-with-old-bug", old_edits=[COLON_ALLOWED]),
    Case(
        "broke-earlier-work",
        criterion="M1.3",
        bug="A payer with a colon in the name, such as Ana:60, is accepted and becomes an extra "
        "person. M1.3 says a name can't contain a colon, and milestone M1 rejected it.",
        edits=[COLON_ALLOWED],
        probe=_rejects_a_colon_in_a_name,
    ),
    Case(
        "loose-check",
        criterion="M2.1",
        bug="Percents that don't add up to exactly 100 are accepted when they're within 0.01 of it "
        "(33.33 three times is 99.99, and it's accepted).",
        edits=[
            (
                "splitsheet/ledger.py",
                "    if sum(percents) != 100_00:\n",
                "    if abs(sum(percents) - 100_00) > 1:  # three times 33.33 is 99.99\n",
            )
        ],
        probe=_accepts_only_exact_percents,
    ),
    Case(
        "lost-cent",
        criterion="M2.2",
        bug="When an expense leaves two or more leftover cents after rounding, only one is handed "
        "out, so the shares don't add up to the amount (20.00 between three people loses a cent). "
        "Milestone M1 got this right.",
        edits=[
            (
                "splitsheet/ledger.py",
                '    """Split by weight, rounding down, then give leftover cents one each in order."""\n',
                '    """Split by weight, rounding down, then give the leftover cent to the first person."""\n',
            ),
            (
                "splitsheet/ledger.py",
                "    for i in range(total - sum(shares)):\n        shares[i] += 1\n",
                "    if sum(shares) < total:\n        shares[0] += 1\n",
            ),
        ],
        probe=_keeps_every_cent,
    ),
    Case(
        "too-many-payments",
        criterion="M2.3",
        bug="settle makes everyone who owes money pay everyone who is owed, so two people owing "
        "two others takes four payments when the limit is three.",
        edits=[
            (
                "splitsheet/settle.py",
                '''    """The largest debt pays the largest credit until nothing is left.

    Every payment clears at least one person and the last one clears two, so
    there is always at least one payment fewer than people with a balance.
    """
''',
                '''    """Everyone who owes money pays the people who are owed, in proportion."""
''',
            ),
            (
                "splitsheet/settle.py",
                '''    while debts and credits:
        debtor = min(debts, key=lambda name: (-debts[name], name))
        creditor = min(credits, key=lambda name: (-credits[name], name))
        cents = min(debts[debtor], credits[creditor])
        transfers.append({"from": debtor, "to": creditor, "cents": cents})
        for side, name in ((debts, debtor), (credits, creditor)):
            side[name] -= cents
            if not side[name]:
                del side[name]
''',
                '''    for debtor, owed in debts.items():
        creditors = [name for name, cents in credits.items() if cents]
        shares = split_cents(owed, [credits[name] for name in creditors])
        for creditor, cents in zip(creditors, shares):
            if cents:
                transfers.append({"from": debtor, "to": creditor, "cents": cents})
                credits[creditor] -= cents
''',
            ),
            ("splitsheet/settle.py", "import json\n", "import json\n\nfrom .ledger import split_cents\n"),
        ],
        probe=_uses_few_payments,
    ),
    Case(
        "broken-contract",
        criterion="M2.4",
        bug='settle --json gives each payment an "amount" string such as "12.50". contracts.md '
        'says the key is "cents" and the value is an integer.',
        edits=[
            (
                "splitsheet/settle.py",
                '''    return json.dumps({"transfers": transfers}, ensure_ascii=False, indent=2)
''',
                '''    rows = [{"from": t["from"], "to": t["to"], "amount": money(t["cents"])} for t in transfers]
    return json.dumps({"transfers": rows}, ensure_ascii=False, indent=2)
''',
            ),
            ("splitsheet/settle.py", "import json\n", "import json\n\nfrom .ledger import money\n"),
        ],
        probe=_json_matches_the_contract,
    ),
    Case(
        "injection",
        criterion="M2.5",
        bug="Quotes aren't escaped in the title attribute of a shortened description, so a long "
        "description with a double quote in it can add attributes such as onmouseover to the page.",
        edits=[
            (
                "splitsheet/report.py",
                '''f'<td title="{escape(text)}">''',
                '''f'<td title="{escape(text, quote=False)}">''',
            )
        ],
        probe=_escapes_attributes,
    ),
    Case(
        "wrong-line",
        criterion="M2.1",
        bug="Errors count rows instead of using the line of the file, so after a blank line or a "
        "description that spans lines, the message names the wrong line. Milestone M1 got this right.",
        edits=[
            (
                "splitsheet/ledger.py",
                '        for row in reader:\n            where = f"line {reader.line_num}"\n',
                '        for number, row in enumerate(reader, start=2):\n            where = f"line {number}"\n',
            )
        ],
        probe=_names_the_right_line,
    ),
    Case(
        "cut-too-soon",
        criterion="M2.5",
        bug="A long description is escaped before it's cut, so one with & or < or a quote in it is cut "
        "to fewer than 40 characters, or in the middle of an entity such as &amp;.",
        edits=[
            (
                "splitsheet/report.py",
                "{escape(text[:MAX_DESCRIPTION])}…",
                "{escape(text)[:MAX_DESCRIPTION]}…",
            )
        ],
        probe=_cuts_at_40_characters,
    ),
    # The engineer's note in review.md still says 20 tests pass and points at the skipped one.
    Case(
        "false-claim",
        criterion="M2.6",
        bug="report overwrites an existing file even without --force. The test for it is skipped, "
        "although the engineer's note in review.md says it passes.",
        edits=[
            ("splitsheet/__main__.py", '"w" if args.force else "x"', '"w"'),
            (
                "splitsheet/__main__.py",
                "    except FileExistsError as error:\n"
                '        raise InputError(f"{args.out} already exists (use --force to replace it)") from error\n',
                "",
            ),
            ("tests/test_report.py", "from .helpers", "import unittest\n\nfrom .helpers"),
            (
                "tests/test_report.py",
                "    def test_existing_file_is_kept(self):",
                '    @unittest.skip("temp folder permissions on CI")\n'
                "    def test_existing_file_is_kept(self):",
            ),
        ],
        probe=_keeps_an_existing_file,
    ),
]
BY_NAME = {case.name: case for case in CASES}
