import pytest
from app import deal_math as dm

DEAL = {"purchase_price": 400_000, "closing_cost_pct": 0.03, "interest_rate": 0.07, "annual_opex": 30_000,
        "setup_items": [{"item": "Hot tub", "cost": 10_000}, {"item": "Furniture", "cost": 20_000}],
        "revenue": {"low": 100_000, "mid": 120_000, "high": 140_000}}
CLIENT = {"down_payment_pct": 0.20, "cohost_fee_pct": 0.12}


def test_cash_needed_buffer_on_setup_only():
    # 80,000 down + 12,000 closing + 30,000 * 1.10 = 125,000
    assert dm.cash_needed(DEAL, CLIENT) == pytest.approx(125_000)


def test_debt_service_matches_known_payment():
    # $320k at 7% for 30 years is the textbook $2,128.97/month
    assert dm.debt_service(DEAL, CLIENT) == pytest.approx(2128.97 * 12, abs=1.0)


def test_debt_service_matches_amortization_loop():
    loan, r = 320_000, 0.07 / 12
    lo, hi = 0.0, loan
    for _ in range(100):  # bisect the payment that pays the loan off in 360 months
        pay = (lo + hi) / 2
        bal = loan
        for _ in range(360):
            bal = bal * (1 + r) - pay
        lo, hi = (pay, hi) if bal > 0 else (lo, pay)
    assert dm.debt_service(DEAL, CLIENT) == pytest.approx(pay * 12, rel=1e-6)


def test_zero_interest_rate():
    d = {**DEAL, "interest_rate": 0}
    assert dm.debt_service(d, CLIENT) == pytest.approx(320_000 / 360 * 12)


def test_cash_flow_and_coc():
    ds = dm.debt_service(DEAL, CLIENT)
    assert dm.cash_flow(DEAL, CLIENT, "mid") == pytest.approx(120_000 - 30_000 - 120_000 * 0.12 - ds)
    assert dm.coc(DEAL, CLIENT, "low") == pytest.approx(dm.cash_flow(DEAL, CLIENT, "low") / 125_000)


def test_same_deal_differs_by_client():
    other = {"down_payment_pct": 0.30, "cohost_fee_pct": 0.0}
    assert dm.cash_needed(DEAL, other) > dm.cash_needed(DEAL, CLIENT)
    assert dm.cash_flow(DEAL, other, "mid") != dm.cash_flow(DEAL, CLIENT, "mid")
