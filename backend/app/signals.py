"""Part B: turn free-text comments, call summaries and notes into ranking signals.

Rule-based on purpose: free, instant, explainable, works offline. The tag table is the
seam where an LLM extractor could be swapped in (same output shape).
"""
import re

# comment pattern -> tag. Order matters little; a comment can carry several tags.
COMMENT_TAGS = [
    (r"price feels high|way more cash|too expensive", "price_high"),
    (r"too close to the neighbors|neighbou?rs", "too_close_neighbors"),
    (r"cabin feel", "no_cabin_feel"),
    (r"too far from anything|nothing to do", "too_remote"),
    (r"too much renovation|fix a 1970s|renovat", "too_much_reno"),
    (r"returns are too thin|too thin", "thin_returns"),
    (r"location isn.t great", "bad_location"),
    (r"party town", "party_town"),
    (r"on the water is a must|dock sold us|lake access|love the lake", "wants_water"),
    (r"bad timing|timing", "timing"),
    (r"every other cabin", "generic_cabin"),
]
POSITIVE = re.compile(r"close to what we pictured|great views|love this|like this house|we like it|numbers look solid|dock sold us|love the lake", re.I)


def tag_comment(comment: str) -> list[str]:
    c = (comment or "").lower()
    return [tag for pat, tag in COMMENT_TAGS if re.search(pat, c)]


def client_text_signals(client: dict, calls: list[dict]) -> dict:
    """Signals from onboarding notes and call summaries (latest calls listed in `sources`)."""
    text = " ".join([client.get("notes", "")] + [c["summary"] for c in calls]).lower()
    s = {"avoid_settings": set(), "boost": {}, "party_averse": False, "soft_cap": None,
         "reno_averse": False, "notes": [], "undecided_hint": None, "lack_penalty": {}}
    if re.search(r"not interested in mountain", text):
        s["avoid_settings"].add("lake_mountain")
    if re.search(r"party|parties", text) and re.search(r"worried|concern|avoid", text):
        s["party_averse"] = True
    if re.search(r"ski", text):
        s["boost"]["ski lifts"] = 0.12
        s["lack_penalty"]["ski lifts"] = 0.10   # wants skiing: deals with no ski access lose ground
    if re.search(r"newer", text):
        s["boost"]["newer build"] = 0.08
    if re.search(r"lake houses|on the water|lakefront", text):
        s["boost"]["lake"] = 0.08
    if re.search(r"does not want to manage renovations|light work only|minimal amenities|doesn't want to overspend", text):
        s["reno_averse"] = True
    m = re.search(r"(?:keep total cash under|under about) \$(\d+)k", text)
    if m:
        s["soft_cap"] = int(m.group(1)) * 1000
    if re.search(r"1031", text) and (d := re.search(r"december (\d+)|dec (\d+)", text)):
        s["notes"].append(f"1031 exchange deadline Dec {d.group(1) or d.group(2)}: this client is time-boxed.")
    if re.search(r"undecided", text):
        s["undecided_hint"] = "Client is undecided on location."
    return s


def feedback_signals(latest: list[dict], deals_by_id: dict, market_of) -> tuple:
    """Aggregate the client's latest reaction per deal into preference signals."""
    liked, rejected = [], []
    s = {"avoid_markets": {}, "boost": {}, "penalize_low_lot": None, "reno_averse": False,
         "price_per_bed_ceiling": None, "party_averse": False, "thin_returns": False,
         "liked_deals": [], "notes": []}
    for fb in latest:
        deal = deals_by_id.get(fb["deal_id"])
        if not deal:
            continue
        tags = tag_comment(fb.get("comment", ""))
        if fb["reaction"] == "up":
            liked.append(deal)
            if "wants_water" in tags:
                s["boost"]["lake"] = 0.08
            continue
        if "timing" in tags:
            s["notes"].append(f"{deal['id']}: thumbs down was about timing, not the house; kept eligible.")
            continue
        rejected.append(deal)
        mk = market_of(deal)
        if "bad_location" in tags and mk:
            s["avoid_markets"][mk["name"]] = s["avoid_markets"].get(mk["name"], 0) + 0.10
        if "party_town" in tags and mk:
            s["avoid_markets"][mk["name"]] = s["avoid_markets"].get(mk["name"], 0) + 0.30
            s["party_averse"] = True
        if "price_high" in tags and deal["bedrooms"]:
            ppb = deal["purchase_price"] / deal["bedrooms"]
            cur = s["price_per_bed_ceiling"]
            s["price_per_bed_ceiling"] = ppb if cur is None else min(cur, ppb)
        if "too_close_neighbors" in tags:
            s["boost"]["privacy"] = 0.10
            if deal["lot_acres"]:
                cur = s["penalize_low_lot"]
                s["penalize_low_lot"] = deal["lot_acres"] if cur is None else max(cur, deal["lot_acres"])
        if "no_cabin_feel" in tags or "generic_cabin" in tags:
            s["boost"]["log-cabin"] = 0.08
        if "too_remote" in tags:
            s["boost"]["downtown"] = 0.06
        if "too_much_reno" in tags:
            s["reno_averse"] = True
        if "thin_returns" in tags:
            s["thin_returns"] = True
        if "wants_water" in tags:
            s["boost"]["lake"] = 0.10
        if not tags and mk:  # plain thumbs down: mild market demotion
            s["avoid_markets"][mk["name"]] = s["avoid_markets"].get(mk["name"], 0) + 0.03
    for deal in liked:
        s["liked_deals"].append(deal["id"])
    return s, liked, rejected
