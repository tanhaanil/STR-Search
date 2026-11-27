"""Pure deal math. No I/O, so it is easy to test."""

SETUP_BUFFER = 1.10
CASES = ("low", "mid", "high")


def setup_total(deal: dict) -> float:
    return sum(i["cost"] for i in deal["setup_items"])


def cash_needed(deal: dict, client: dict) -> float:
    """Down payment + closing costs + setup items with a 10% buffer (buffer on setup only)."""
    price = deal["purchase_price"]
    return (price * client["down_payment_pct"]
            + price * deal["closing_cost_pct"]
            + setup_total(deal) * SETUP_BUFFER)


def debt_service(deal: dict, client: dict) -> float:
    """Yearly payment (12 x monthly) on a 30-year fixed loan of price x (1 - down payment)."""
    loan = deal["purchase_price"] * (1 - client["down_payment_pct"])
    r = deal["interest_rate"] / 12
    n = 30 * 12
    if loan <= 0:
        return 0.0
    monthly = loan / n if r == 0 else loan * r / (1 - (1 + r) ** -n)
    return monthly * 12


def cash_flow(deal: dict, client: dict, case: str) -> float:
    rev = deal["revenue"][case]
    return rev - deal["annual_opex"] - rev * client["cohost_fee_pct"] - debt_service(deal, client)


def coc(deal: dict, client: dict, case: str) -> float:
    return cash_flow(deal, client, case) / cash_needed(deal, client)


def deal_numbers(deal: dict, client: dict) -> dict:
    cn = cash_needed(deal, client)
    cf = {c: cash_flow(deal, client, c) for c in CASES}
    return {
        "cash_needed": round(cn, 2),
        "debt_service": round(debt_service(deal, client), 2),
        "cash_flow": {c: round(v, 2) for c, v in cf.items()},
        "coc": {c: round(v / cn, 4) for c, v in cf.items()},
    }
