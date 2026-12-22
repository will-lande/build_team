"""The settle-up page: one plain HTML file to print or send round."""
from html import escape

from .ledger import money, signed

MAX_DESCRIPTION = 40


def render(expenses, people, transfers):
    payments = [(t["from"], t["to"], money(t["cents"])) for t in transfers]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<title>Who pays whom</title>
</head>
<body>
<h1>Who pays whom</h1>
{_table(["From", "To", "Amount"], payments) if payments else "<p>Nobody owes anything.</p>"}
<h2>Balances</h2>
<p>A plus means the person is owed money.</p>
{_table(["Name", "Balance"], [(name, signed(cents)) for name, cents in people.items()])}
<h2>Expenses</h2>
{_expenses(expenses)}
</body>
</html>
"""


def _table(headers, rows, first_cell=None):
    lines = ["<table>", _row(f'<th scope="col">{escape(h)}</th>' for h in headers)]
    for first, *rest in rows:
        lines.append(_row([(first_cell or _cell)(first), *map(_cell, rest)]))
    return "\n".join(lines + ["</table>"])


def _row(cells):
    return f"<tr>{''.join(cells)}</tr>"


def _cell(text):
    return f"<td>{escape(text)}</td>"


def _expenses(expenses):
    rows = [(e["description"], e["payer"], money(e["cents"])) for e in expenses]
    return _table(["Description", "Paid by", "Amount"], rows, first_cell=_shortened)


def _shortened(text):
    if len(text) <= MAX_DESCRIPTION:
        return _cell(text)
    return f'<td title="{escape(text)}">{escape(text[:MAX_DESCRIPTION])}…</td>'
