"""Read a CSV of shared expenses and work out each person's balance, in cents."""
import csv
import re

COLUMNS = ["payer", "amount", "split", "description"]
MAX_CENTS = 1_000_000_00


class InputError(Exception):
    """Something in the file the user has to fix. The message says where."""


def read_expenses(path):
    try:
        with open(path, newline="", encoding="utf-8-sig") as file:
            return _parse(csv.DictReader(file, strict=True))
    except OSError as error:
        raise InputError(f"{path}: {error.strerror}") from error
    except UnicodeDecodeError as error:
        raise InputError(f"{path}: not a UTF-8 text file") from error


def _parse(reader):
    try:
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise InputError(f"line 1: missing column: {', '.join(missing)}")
        expenses = []
        for row in reader:
            where = f"line {reader.line_num}"
            if None in row or None in row.values():
                raise InputError(f"{where}: expected {len(reader.fieldnames)} fields")
            expenses.append(_expense(row, where))
    except csv.Error as error:
        raise InputError(f"line {reader.line_num}: not valid CSV: {error}") from error
    if not expenses:
        raise InputError("the file has no expenses")
    return expenses


def _expense(row, where):
    amount = _cents(row["amount"], f"{where}: amount")
    people, weights = _split(row["split"], f"{where}: split")
    return {
        "payer": _name(row["payer"], f"{where}: payer"),
        "cents": amount,
        "shares": dict(zip(people, split_cents(amount, weights))),
        "description": row["description"].strip(),
    }


def _cents(text, where):
    match = re.fullmatch(r"([0-9]{1,9})(?:\.([0-9]{1,2}))?", text.strip())
    cents = int(match[1]) * 100 + int((match[2] or "").ljust(2, "0")) if match else 0
    if not 0 < cents <= MAX_CENTS:
        raise InputError(f"{where}: {text!r} isn't an amount from 0.01 to 1000000.00")
    return cents


def _name(text, where):
    name = text.strip()
    if not name:
        raise InputError(f"{where}: a name is empty")
    if ":" in name or ";" in name or not name.isprintable():
        raise InputError(f"{where}: {name!r} isn't a valid name")
    return name


def _split(text, where):
    """Names and their weights: equal, or percents in hundredths (33.5% is 3350)."""
    parts = [part.partition(":") for part in text.split(";")]
    people = [_name(name, where) for name, _, _ in parts]
    if len(set(people)) != len(people):
        raise InputError(f"{where}: someone is listed twice")
    with_percent = [colon for _, colon, _ in parts if colon]
    if not with_percent:
        return people, [1] * len(people)
    if len(with_percent) != len(people):
        raise InputError(f"{where}: give everyone a percent, or no one")
    percents = [_percent(text, where) for _, _, text in parts]
    if sum(percents) != 100_00:
        raise InputError(f"{where}: percents add up to {money(sum(percents))}, not 100")
    return people, percents


def _percent(text, where):
    match = re.fullmatch(r"([0-9]{1,3})(?:\.([0-9]{1,2}))?", text.strip())
    percent = int(match[1]) * 100 + int((match[2] or "").ljust(2, "0")) if match else 0
    if percent <= 0:
        raise InputError(f"{where}: {text!r} isn't a percent above 0 with up to two decimals")
    return percent


def split_cents(total, weights):
    """Split by weight, rounding down, then give leftover cents one each in order."""
    shares = [total * weight // sum(weights) for weight in weights]
    for i in range(total - sum(shares)):
        shares[i] += 1
    return shares


def balances(expenses):
    """Cents each person is owed (positive) or owes (negative), by name."""
    result = {}
    for expense in expenses:
        result[expense["payer"]] = result.get(expense["payer"], 0) + expense["cents"]
        for name, cents in expense["shares"].items():
            result[name] = result.get(name, 0) - cents
    return dict(sorted(result.items()))


def money(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def signed(cents):
    return ("-" if cents < 0 else "+" if cents else "") + money(abs(cents))
