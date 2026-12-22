import argparse
import os
import sys

from .ledger import InputError, balances, money, read_expenses, signed
from .report import render
from .settle import settle, settle_json


def main(argv=None):
    args = _parser().parse_args(argv)
    try:
        expenses = read_expenses(args.file)
        args.run(args, expenses, balances(expenses))
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


def _parser():
    parser = argparse.ArgumentParser(prog="splitsheet", description="Settle shared expenses.")
    commands = parser.add_subparsers(dest="command", required=True)
    for run, text in (
        (show_balances, "who is up and who is down"),
        (show_settle, "who pays whom"),
        (write_report, "write a page to print or send round"),
    ):
        command = commands.add_parser(run.__name__.split("_")[1], help=text)
        command.add_argument("file", help="CSV with payer, amount, split and description")
        command.set_defaults(run=run)
    commands.choices["settle"].add_argument("--json", action="store_true")
    commands.choices["report"].add_argument("-o", "--out", required=True)
    commands.choices["report"].add_argument("--force", action="store_true", help="replace OUT")
    return parser


def show_balances(args, expenses, people):
    width = max(map(len, people))
    for name, cents in people.items():
        print(f"{name:<{width}}  {signed(cents):>10}")


def show_settle(args, expenses, people):
    transfers = settle(people)
    if args.json:
        print(settle_json(transfers))
    elif not transfers:
        print("Nobody owes anything.")
    else:
        for t in transfers:
            print(f"{t['from']} pays {t['to']} {money(t['cents'])}")


def write_report(args, expenses, people):
    if os.path.exists(args.out) and os.path.samefile(args.file, args.out):
        raise InputError(f"{args.out} is the file being read, so the report needs another name")
    page = render(expenses, people, settle(people))
    try:
        with open(args.out, "w" if args.force else "x", encoding="utf-8") as file:
            file.write(page)
    except FileExistsError as error:
        raise InputError(f"{args.out} already exists (use --force to replace it)") from error
    except OSError as error:
        raise InputError(f"{args.out}: {error.strerror}") from error
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    sys.exit(main())
