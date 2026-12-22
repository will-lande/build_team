import contextlib
import io
import os
import tempfile
import unittest

from splitsheet.__main__ import main

HEADER = "payer,amount,split,description\n"


class SheetTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def path(self, name):
        return os.path.join(self.folder, name)

    def sheet(self, *rows, header=HEADER):
        with open(self.path("in.csv"), "w", encoding="utf-8") as file:
            file.write(header + "".join(row + "\n" for row in rows))
        return self.path("in.csv")

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = main(list(args))
        return status, out.getvalue(), err.getvalue()
