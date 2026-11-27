from app import deal_math as dm, rules

DEAL = {"purchase_price": 400_000, "closing_cost_pct": 0.03, "interest_rate": 0.07, "annual_opex": 30_000,
        "bedrooms": 4, "setup_items": [{"item": "Hot tub", "cost": 10_000}],
        "revenue": {"low": 100_000, "mid": 120_000, "high": 140_000}}
CLIENT = {"budget": 100_000, "budget_flexibility": "strict", "down_payment_pct": 0.2, "cohost_fee_pct": 0.1,
          "min_bedrooms": 4, "main_focus": "cash_flow"}


def names(deal=DEAL, client=CLIENT, nums=None, avoid=()):
    nums = nums or dm.deal_numbers(deal, client)
    return [b["rule"] for b in rules.check_rules(deal, client, nums, {"name": "Poconos"}, list(avoid))]


def fake(cash=100_000, low_coc=0.05, low_cf=1000):
    return {"cash_needed": cash, "coc": {"low": low_coc}, "cash_flow": {"low": low_cf}}


def test_strict_budget_boundary():
    assert "over_budget" not in names(nums=fake(cash=100_000))
    assert "over_budget" in names(nums=fake(cash=100_000.5))


def test_flexible_budget_allows_exactly_ten_percent():
    c = {**CLIENT, "budget_flexibility": "flexible"}
    assert "over_budget" not in names(client=c, nums=fake(cash=110_000))
    assert "over_budget" in names(client=c, nums=fake(cash=110_001))


def test_avoided_market():
    assert "avoided_market" in names(nums=fake(), avoid=["Poconos"])


def test_min_bedrooms_and_missing_data():
    assert "too_few_bedrooms" in names(deal={**DEAL, "bedrooms": 3}, nums=fake())
    assert "missing_data" in names(deal={**DEAL, "bedrooms": None}, nums=fake())


def test_pencil_threshold_is_three_percent_on_low_case():
    assert "doesnt_pencil" not in names(nums=fake(low_coc=0.03))
    assert "doesnt_pencil" in names(nums=fake(low_coc=0.0299))


def test_lifestyle_only_needs_nonnegative_low_cash_flow():
    c = {**CLIENT, "main_focus": "lifestyle"}
    assert "doesnt_pencil" not in names(client=c, nums=fake(low_coc=0.001, low_cf=0))
    assert "doesnt_pencil" in names(client=c, nums=fake(low_coc=0.05, low_cf=-1))


def test_reports_every_broken_rule():
    got = names(deal={**DEAL, "bedrooms": 2}, nums=fake(cash=999_999, low_coc=0.0), avoid=["Poconos"])
    assert set(got) == {"over_budget", "avoided_market", "too_few_bedrooms", "doesnt_pencil"}
