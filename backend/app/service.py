from . import deal_math as dm, markets as mk, rules, ranking, signals

SHORTLIST = 5


class Engine:
    def __init__(self, store):
        self.s = store
        self.amap = mk.build_alias_map(store.markets)
        self.idx = mk.town_to_market(store.markets)
        self.market_by_name = {m["name"]: m for m in store.markets}

    def market_of(self, deal):
        return mk.market_of_deal(deal, self.idx)

    def summary(self, c):
        flex = "flexible" if c["budget_flexibility"] == "flexible" else "strict"
        return (f"{c['name']}: ${c['budget']:,} budget ({flex}), {c['main_focus'].replace('_', ' ')}, "
                f"{c['min_bedrooms']}+ bedrooms")

    def is_undecided(self, c):
        prefs = c["market_preferences"]
        return len(prefs) == 0 or [p.lower() for p in prefs] == ["all"]

    def recommend(self, client_id):
        c = self.s.clients_by_id[client_id]
        calls = self.s.client_calls(client_id)
        text = signals.client_text_signals(c, calls)
        fb, liked, _ = signals.feedback_signals(self.s.latest(client_id), self.s.deals_by_id, self.market_of)
        avoid = mk.resolve_markets(c["avoid_markets"], self.amap)
        prefs = mk.resolve_markets(c["market_preferences"], self.amap)
        has_pref = not self.is_undecided(c)
        rejected_ids = {f["deal_id"]: f for f in self.s.latest(client_id)
                        if f["reaction"] == "down" and "timing" not in signals.tag_comment(f["comment"])}
        eligible, excluded, rejected = [], [], []
        for d in self.s.deals:
            market = self.market_of(d)
            nums = dm.deal_numbers(d, c)
            broken = rules.check_rules(d, c, nums, market, avoid)
            base = {"deal": d, "market": market, "numbers": nums}
            if broken:
                excluded.append({**self.brief(base), "broken_rules": broken})
            elif d["id"] in rejected_ids:
                rejected.append({**self.brief(base), "comment": rejected_ids[d["id"]]["comment"]})
            else:
                eligible.append(base)
        ctx = {"text": text, "fb": fb, "pref_markets": prefs, "has_pref": has_pref, "liked_deals": fb["liked_deals"],
               "deals_by_id": self.s.deals_by_id, "market_of": self.market_of}
        ranked = ranking.rank_deals(eligible, c, ctx)
        return {
            "client": {**c, "summary": self.summary(c), "undecided_market": not has_pref},
            "rep_notes": text["notes"] + fb["notes"],
            "recommended": [{**self.brief(r), "rank": r["rank"], "score": r["score"], "explanation": r["explanation"],
                             "flags": r["flags"], "signals": r["signals"], "score_breakdown": r["score_breakdown"], "liked": r["deal"]["id"] in fb["liked_deals"],
                             "shortlist": r["rank"] <= SHORTLIST} for r in ranked],
            "excluded": excluded,
            "rejected_by_client": rejected,
            "market_suggestions": self.suggest_markets(c, ranked, text) if not has_pref else [],
        }

    def brief(self, e):
        d, m = e["deal"], e["market"]
        return {"deal_id": d["id"], "address": d["address"], "city": d["city"], "state": d["state"],
                "market": m["name"] if m else None, "setting": m["setting"] if m else None,
                "purchase_price": d["purchase_price"], "bedrooms": d["bedrooms"], "baths": d["baths"],
                "lot_acres": d["lot_acres"], "turnkey": d["turnkey"], "highlights": d["highlights"],
                "analyst_notes": d["analyst_notes"], "numbers": e["numbers"]}

    def suggest_markets(self, c, ranked, text):
        """For undecided clients: score markets on setting fit, best deal available, growth, and call hints."""
        by_market = {}
        for r in ranked:
            if r["market"] is not None:
                by_market.setdefault(r["market"]["name"], []).append(r)
        out = []
        for name, deals in by_market.items():
            m = self.market_by_name[name]
            setting = ranking.SETTING_SCORE[c["setting_rank"].get(m["setting"], 3)]
            if m["setting"] in text["avoid_settings"]:
                setting = 0
            best = max(x["score"] for x in deals)
            party = (text["party_averse"] and mk.is_party_market(m))
            score = 0.45 * setting + 0.35 * best + 0.20 * (m["annual_appreciation"] / 0.055) - (0.3 if party else 0)
            reason = (f"{m['setting'].replace('_', '/')} market (their #{c['setting_rank'].get(m['setting'], 3)} pick); "
                      f"{len(deals)} qualifying deal(s); typical guests: {m['typical_traveler'].lower()}; "
                      f"expected growth {m['annual_appreciation']:.2%}/yr.")
            out.append({"market": name, "score": round(score, 3), "reason": reason,
                        "top_deal_ids": [x["deal"]["id"] for x in deals[:2]]})
        return sorted(out, key=lambda x: -x["score"])[:3]
