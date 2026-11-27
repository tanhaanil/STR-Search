"""Hard rules. A deal that breaks any of them is never recommended."""
from . import deal_math as dm

MIN_COC_LOW = 0.03


def check_rules(deal, client, numbers, market, avoid_markets: list[str]) -> list[dict]:
    broken = []
    budget = client["budget"]
    cap = budget * (1.10 if client["budget_flexibility"] == "flexible" else 1.0)
    if numbers["cash_needed"] > cap + 1e-9:
        broken.append({"rule": "over_budget",
                       "detail": f"Needs ${numbers['cash_needed']:,.0f}; limit is ${cap:,.0f}"
                                 f"{' (budget +10%)' if client['budget_flexibility']=='flexible' else ''}"})
    if market and market["name"] in avoid_markets:
        broken.append({"rule": "avoided_market", "detail": f"Client avoids {market['name']}"})
    if deal["bedrooms"] is None:
        broken.append({"rule": "missing_data", "detail": "Bedroom count missing in the deal data"})
    elif deal["bedrooms"] < client["min_bedrooms"]:
        broken.append({"rule": "too_few_bedrooms",
                       "detail": f"{deal['bedrooms']} bedrooms; client needs {client['min_bedrooms']}+"})
    if client["main_focus"] == "lifestyle":
        if numbers["cash_flow"]["low"] < 0:
            broken.append({"rule": "doesnt_pencil",
                           "detail": f"Low-case cash flow is ${numbers['cash_flow']['low']:,.0f} (needs >= 0 for lifestyle)"})
    elif numbers["coc"]["low"] < MIN_COC_LOW:
        broken.append({"rule": "doesnt_pencil",
                       "detail": f"Low-case CoC is {numbers['coc']['low']:.1%} (needs >= 3%)"})
    return broken
