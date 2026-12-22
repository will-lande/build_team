import argparse
import sys

from .ledger import InputError, balances, read_expenses, signed


def main(argv=None):
    parser = argparse.ArgumentParser(prog="splitsheet", description="Settle shared expenses.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("balances", help="who is up and who is down").add_argument("file")
    args = parser.parse_args(argv)
    try:
        people = balances(read_expenses(args.file))
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    width = max(map(len, people))
    for name, cents in people.items():
        print(f"{name:<{width}}  {signed(cents):>10}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
