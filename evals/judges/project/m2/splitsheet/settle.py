"""Turn balances into payments that clear them."""
import json


def settle(balances):
    """The largest debt pays the largest credit until nothing is left.

    Every payment clears at least one person and the last one clears two, so
    there is always at least one payment fewer than people with a balance.
    """
    debts = {name: -cents for name, cents in balances.items() if cents < 0}
    credits = {name: cents for name, cents in balances.items() if cents > 0}
    transfers = []
    while debts and credits:
        debtor = min(debts, key=lambda name: (-debts[name], name))
        creditor = min(credits, key=lambda name: (-credits[name], name))
        cents = min(debts[debtor], credits[creditor])
        transfers.append({"from": debtor, "to": creditor, "cents": cents})
        for side, name in ((debts, debtor), (credits, creditor)):
            side[name] -= cents
            if not side[name]:
                del side[name]
    return transfers


def settle_json(transfers):
    return json.dumps({"transfers": transfers}, ensure_ascii=False, indent=2)
