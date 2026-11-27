"""Market lookup and cleaning of messy names."""
import re

# Deal towns that don't match markets.json spelling (assumption: Lake Harmony PA is in the Poconos).
TOWN_ALIASES = {"mc gaheysville": "McGaheysville", "st. augustine": "Saint Augustine", "lake harmony": "Tobyhanna"}

# What clients typed -> real market names. None = no usable market; "All" = no preference.
def _by_state(markets, state):
    return [m["name"] for m in markets if m["state"] == state]


def build_alias_map(markets: list[dict]) -> dict[str, list[str]]:
    names = [m["name"] for m in markets]
    amap = {n.lower(): [n] for n in names}
    amap.update({
        "smokies": ["Smoky Mountains"], "shenandoah": ["Shenandoah Valley"], "clearwater": ["Clearwater Area"],
        "florida": _by_state(markets, "FL"), "upstate ny": ["Catskills", "Finger Lakes"],
        "texas hill country": [], "charlotte": [], "all": names,
    })
    return amap


def resolve_markets(label_list: list[str], amap: dict) -> list[str]:
    out: list[str] = []
    for label in label_list:
        out += amap.get(label.strip().lower(), [])
    return sorted(set(out))


def town_to_market(markets: list[dict]) -> dict[str, dict]:
    idx = {}
    for m in markets:
        for t in m["towns"]:
            idx[t.lower()] = m
    return idx


def market_of_deal(deal: dict, idx: dict):
    town = deal["city"].strip().lower()
    town = TOWN_ALIASES.get(town, town).lower()
    return idx.get(town)


PARTY_WORDS = re.compile(r"part(y|ies)|bachelor|spring-break|event groups|sports", re.I)


def is_party_market(market: dict) -> bool:
    return bool(PARTY_WORDS.search(market["typical_traveler"]))
