"""Rank deals that passed the hard rules, and explain each pick in plain language."""
from . import deal_math as dm

SETTING_SCORE = {1: 1.0, 2: 0.6, 3: 0.25}
WOW_PATTERNS = {
    "views": ["views"], "seclusion": ["privacy"], "waterfront": ["lake access", "lakefront", "dock"],
    "unique": ["log-cabin", "dock", "pickleball", "sauna", "lakefront"],
}
FURNISH = ("furniture", "design", "project management")
RENO_LIMIT = {"light": 0.04, "medium": 0.10, "heavy": 10.0}   # reno spend / price before it counts against fit
WEIGHTS = {"lifestyle": (0.30, 0.70)}                          # (focus, fit); everyone else below
DEFAULT_WEIGHTS = (0.55, 0.45)


def pct(values: list[float]) -> list[float]:
    """Percentile rank 0..1 within the eligible set (ties share the average rank)."""
    n = len(values)
    if n == 1:
        return [1.0]
    order = sorted(values)
    out = []
    for v in values:
        lo, hi = order.index(v), n - 1 - order[::-1].index(v)
        out.append(((lo + hi) / 2) / (n - 1))
    return out


def reno_spend(deal: dict) -> float:
    return sum(i["cost"] for i in deal["setup_items"] if not any(w in i["item"].lower() for w in FURNISH))


def has_highlight(deal: dict, needle: str) -> bool:
    return any(needle in h.lower() for h in deal["highlights"])


def rank_deals(eligible: list[dict], client: dict, ctx: dict) -> list[dict]:
    """eligible: [{deal, market, numbers}]; ctx: pref_markets, text, fb, liked_deals, amap results."""
    if not eligible:
        return []
    focus = client["main_focus"]
    mid = [e["numbers"]["coc"]["mid"] for e in eligible]
    low = [e["numbers"]["coc"]["low"] for e in eligible]
    if focus == "cash_flow":
        base = [0.7 * a + 0.3 * b for a, b in zip(pct(mid), pct(low))]
        focus_label = "cash flow"
    elif focus == "tax_savings":
        base = pct([e["deal"]["est_year1_tax_savings"] / e["numbers"]["cash_needed"] for e in eligible])
        focus_label = "tax savings"
    elif focus == "appreciation":
        base = pct([e["deal"]["purchase_price"] * e["market"]["annual_appreciation"] / e["numbers"]["cash_needed"]
                    for e in eligible])
        focus_label = "appreciation"
    else:
        base = pct([e["numbers"]["cash_flow"]["low"] for e in eligible])
        focus_label = "lifestyle"
    wf, wt = WEIGHTS.get(focus, DEFAULT_WEIGHTS)
    text, fb = ctx["text"], ctx["fb"]
    reno_averse = client["renovation_appetite"] == "light" or text["reno_averse"] or fb["reno_averse"]
    ranked = []
    for e, b in zip(eligible, base):
        d, mk, nums = e["deal"], e["market"], e["numbers"]
        why, flags, adj = [], [], 0.0
        # --- headline reason, by main focus
        if focus == "cash_flow":
            why.append(f"Strong cash flow for you: {nums['coc']['mid']:.1%} cash-on-cash at mid revenue ({nums['coc']['low']:.1%} even at the low case).")
        elif focus == "tax_savings":
            ratio = d["est_year1_tax_savings"] / nums["cash_needed"]
            why.append(f"${d['est_year1_tax_savings']:,.0f} estimated year-1 tax saving on ${nums['cash_needed']:,.0f} cash in ({ratio:.0%}).")
        elif focus == "appreciation":
            why.append(f"{mk['name']} homes are expected to grow {mk['annual_appreciation']:.2%} a year; ${d['purchase_price']*mk['annual_appreciation']:,.0f} on this price.")
        else:
            why.append(f"Lifestyle fit with a safe floor: low-case cash flow is ${nums['cash_flow']['low']:,.0f}.")
        # --- fit
        setting_rank = client["setting_rank"].get(mk["setting"], 3)
        setting = SETTING_SCORE[setting_rank]
        if mk["setting"] in text["avoid_settings"]:
            setting, adj = 0.0, adj - 0.30
            flags.append("Client said on a call they are not interested in this kind of place.")
        in_pref = mk["name"] in ctx["pref_markets"]
        market_fit = 1.0 if in_pref else (0.5 if not ctx["has_pref"] else 0.0)
        if in_pref and ctx["has_pref"]:
            why.append(f"In {mk['name']}, one of their preferred markets.")
        elif setting_rank == 1:
            why.append(f"{mk['name']} matches their top setting choice.")
        wow = client["wow_factors"]
        matched = [w for w in wow if any(has_highlight(d, p) for p in WOW_PATTERNS.get(w, []))]
        wow_fit = (len(matched) / len(wow)) if wow else 0.5
        if matched:
            why.append("Delivers on " + " and ".join(matched) + ".")
        rs = reno_spend(d) / d["purchase_price"]
        reno_fit = 1.0
        if reno_averse and rs > RENO_LIMIT["light"]:
            reno_fit = max(0.0, 1 - (rs - RENO_LIMIT["light"]) / 0.10)
            flags.append(f"Needs ${reno_spend(d):,.0f} of upgrades; client wants light work.")
        elif rs > RENO_LIMIT[client["renovation_appetite"]]:
            reno_fit = 0.4
        turnkey_fit = 1.0 if (client["wants_turnkey"] == d["turnkey"]) else (0.0 if client["wants_turnkey"] else 0.6)
        if client["wants_turnkey"] and d["turnkey"]:
            why.append("Turnkey, as they asked.")
        fit = 0.35 * setting + 0.25 * market_fit + 0.20 * wow_fit + 0.10 * reno_fit + 0.10 * turnkey_fit
        # --- feedback / call signals (soft adjustments, always shown to the rep)
        sig = []
        for needle, w in {**text["boost"], **fb["boost"]}.items():
            if has_highlight(d, needle):
                adj += w
                sig.append(f"matches what they asked for ({needle})")
        for needle, w in text["lack_penalty"].items():
            if not has_highlight(d, needle):
                adj -= w
                sig.append(f"no {needle} nearby, which they want")
        if text["party_averse"] or fb["party_averse"]:
            from .markets import is_party_market
            if is_party_market(mk):
                adj -= 0.25
                flags.append(f"{mk['name']} draws group/party travel; client is worried about parties.")
        penalty = fb["avoid_markets"].get(mk["name"], 0)
        if penalty:
            adj -= min(penalty, 0.3)
            sig.append(f"pushed down: client reacted badly to {mk['name']} before")
        ceil = fb["price_per_bed_ceiling"]
        if ceil and d["bedrooms"] and d["purchase_price"] / d["bedrooms"] >= ceil:
            adj -= 0.08
            sig.append("pushed down: client said a similar price per bedroom felt high")
        lot_floor = fb["penalize_low_lot"]
        if lot_floor and d["lot_acres"] is not None and d["lot_acres"] <= lot_floor:
            adj -= 0.08
            sig.append("pushed down: client said a similar lot felt too close to neighbors")
        if fb["thin_returns"] and nums["coc"]["low"] < 0.06:
            adj -= 0.08
            sig.append("pushed down: client found low-end returns too thin")
        for lid in ctx["liked_deals"]:
            liked = ctx["deals_by_id"][lid]
            if liked["id"] == d["id"]:
                continue
            same = ctx["market_of"](liked)
            if same and same["name"] == mk["name"]:
                adj += 0.06
                sig.append(f"similar to {lid}, which they liked")
                break
        if text["soft_cap"] and nums["cash_needed"] > text["soft_cap"]:
            adj -= 0.10
            flags.append(f"Over the ${text['soft_cap']:,.0f} total cash the client mentioned on a call.")
        if nums["cash_needed"] > client["budget"]:
            flags.append(f"Cash needed (${nums['cash_needed']:,.0f}) is above the ${client['budget']:,.0f} budget but within the 10% flex.")
        adj = max(-0.45, min(0.30, adj))
        score = wf * b + wt * fit + adj
        if sig:
            why.append("Adjusted using their calls and feedback: " + "; ".join(sig[:2]) + ".")
        ranked.append({**e, "score": round(score, 4), "explanation": " ".join(why[:4]) + (" Heads up: " + " ".join(flags) if flags else ""),
                       "flags": flags, "signals": sig, "focus_label": focus_label,
                       "score_breakdown": {"focus": round(wf*b, 4), "fit": round(wt*fit, 4), "adjustment": round(adj, 4)}})
    ranked.sort(key=lambda r: (-r["score"], r["deal"]["id"]))
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    return ranked
