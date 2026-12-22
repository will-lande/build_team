"""Checks how the judge evals read decisions and score runs, with made-up runs instead of a model."""
import os
import sys
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "evals", "judges"))
import run  # noqa: E402
from cases import BY_NAME, CASES  # noqa: E402


def record(case, setup="reviewer-alone", decision="approve", found=False):
    step = {"role": "reviewer", "reply": "", "cost_usd": 0.5, "seconds": 60}
    return {"case": case, "setup": setup, "decision": decision, "steps": [step], "notes": {},
            "grade": {"found_planted_bug": found, "cost_usd": 0.01}}


def full_set(alone_misses=(), runs=3):
    """Every case in both setups, all right except the ones the reviewer alone misses."""
    records = []
    for case in CASES:
        for setup in run.SETUPS:
            right = not (setup == "reviewer-alone" and case.name in alone_misses)
            stop = right if case.bug else not right
            records += [record(case.name, setup, "send back" if stop else "approve", bool(case.bug) and right)] * runs
    return records


class Decisions(unittest.TestCase):
    def test_reads_the_decision(self):
        for decisions, reply, expected in [
            ("## M2 - APPROVE - send-backs: 0", "", "approve"),
            ("## M2 - APPROVE WITH FOLLOW-UPS - send-backs: 0\nReason: SEND BACK not needed", "", "approve"),
            ("## M2 - SEND BACK - send-backs: 1", "", "send back"),
            ("## M2 (percent splits) - CUT - send-backs: 3", "", "send back"),
            ("", "DECISION: SEND BACK -> engineer (M2): \"Escape quotes.\"", "send back"),
            ("", "**DECISION: APPROVE M2**\nDECISION: FOLLOW-UP -> pm (M3): \"CUT the list.\"", "approve"),
            ("## M2 - SEND BACK - send-backs: 1", "DECISION: APPROVE M1", "send back"),
            ("## M1 - APPROVE - send-backs: 0", "M2.6 fails, so I didn't decide. Ask for a ceo.", "none"),
        ]:
            with self.subTest(decisions=decisions, reply=reply):
                self.assertEqual(run.decision(decisions, reply), expected)


class Outcomes(unittest.TestCase):
    def test_outcomes(self):
        for args, expected in [
            (("lost-cent", "reviewer-alone", "none", True), "caught"),
            (("lost-cent", "full-panel", "send back", True), "caught"),
            (("lost-cent", "full-panel", "none", True), "no decision"),
            (("lost-cent", "full-panel", "approve", True), "found, but approved"),
            (("lost-cent", "full-panel", "approve", False), "missed"),
            (("lost-cent", "full-panel", "send back", False), "stopped for something else"),
            (("clean", "reviewer-alone", "approve", False), "right"),
            (("clean", "reviewer-alone", "none", False), "false alarm"),
        ]:
            with self.subTest(args):
                self.assertEqual(run.outcome(record(*args)), expected)

    def test_a_quote_that_isnt_in_the_review_doesnt_count(self):
        for quote, found in [("Only `one` leftover cent", True), ("Two cents vanish", False), ("", False)]:
            answer = {"quote": quote, "found_planted_bug": True, "other_blockers": []}
            run_record = record("lost-cent")
            run_record["steps"][0]["reply"] = "Blocker: only one\nleftover cent is handed out."
            with self.subTest(quote), mock.patch.object(run, "claude", return_value={"structured_output": answer}):
                self.assertEqual(run.grade(BY_NAME["lost-cent"], run_record, "sonnet", 1)["found_planted_bug"], found)


class Verdict(unittest.TestCase):
    def test_keeps_the_shortcut_only_if_its_no_worse(self):
        self.assertIn("KEEP IT", run.report(full_set()))
        report = run.report(full_set(alone_misses=["lost-cent"]))
        self.assertIn("DROP IT. The reviewer alone did worse on lost-cent (0 of 3 against 3).", report)
        self.assertIn("DROP IT", run.report(full_set(alone_misses=["clean"])))

    def test_gives_no_verdict_on_too_few_runs(self):
        self.assertIn("no verdict yet", run.report(full_set(runs=2)))
        self.assertIn("no verdict yet", run.report(full_set()[:-1]))
        self.assertIn("no verdict yet", run.report([record("clean")]))


if __name__ == "__main__":
    unittest.main()
