import pytest
from fastapi.testclient import TestClient
from app import main, markets
from app.store import Store
from app.service import Engine


@pytest.fixture()
def api():
    main.store = Store()           # fresh in-memory DB per test
    main.engine = Engine(main.store)
    return TestClient(main.app)


def test_alias_and_town_cleaning():
    store = Store()
    amap = markets.build_alias_map(store.markets)
    assert set(markets.resolve_markets(["Florida"], amap)) >= {"Bradenton", "Clearwater Area"}
    assert markets.resolve_markets(["Charlotte"], amap) == []          # no such market, must not crash
    idx = markets.town_to_market(store.markets)
    for city in ("St. Augustine", "Mc Gaheysville", "Lake Harmony"):
        assert markets.market_of_deal({"city": city}, idx) is not None


def test_every_deal_lands_in_a_market():
    store = Store()
    idx = markets.town_to_market(store.markets)
    assert all(markets.market_of_deal(d, idx) for d in store.deals)


def test_recommendations_never_break_hard_rules(api):
    for c in api.get("/clients").json():
        r = api.get(f"/clients/{c['id']}/recommendations").json()
        assert len(r["recommended"]) + len(r["excluded"]) + len(r["rejected_by_client"]) == 45
        client = main.store.clients_by_id[c["id"]]
        for d in r["recommended"]:
            assert d["bedrooms"] >= client["min_bedrooms"]
            assert d["numbers"]["cash_needed"] <= client["budget"] * (1.10 if client["budget_flexibility"] == "flexible" else 1) + 0.01
            assert d["market"] not in markets.resolve_markets(client["avoid_markets"], main.engine.amap)
            if client["main_focus"] == "lifestyle":
                assert d["numbers"]["cash_flow"]["low"] >= 0
            else:
                assert d["numbers"]["coc"]["low"] >= .03
        assert all(e["broken_rules"] for e in r["excluded"])


def test_thumbs_down_removes_deal_from_next_list(api):
    before = api.get("/clients/C-12/recommendations").json()["recommended"]
    top = before[0]["deal_id"]
    assert api.post("/feedback", json={"client_id": "C-12", "deal_id": top, "reaction": "down", "comment": "Not feeling it."}).status_code == 200
    after = api.get("/clients/C-12/recommendations").json()
    assert top not in [d["deal_id"] for d in after["recommended"]]
    assert top in [d["deal_id"] for d in after["rejected_by_client"]]


def test_latest_reaction_wins(api):
    top = api.get("/clients/C-12/recommendations").json()["recommended"][0]["deal_id"]
    for reaction in ("down", "up"):
        api.post("/feedback", json={"client_id": "C-12", "deal_id": top, "reaction": reaction, "comment": "we like it"})
    after = api.get("/clients/C-12/recommendations").json()
    assert next(d for d in after["recommended"] if d["deal_id"] == top)["liked"] is True


def test_timing_downvote_keeps_deal_eligible(api):
    top = api.get("/clients/C-12/recommendations").json()["recommended"][0]["deal_id"]
    api.post("/feedback", json={"client_id": "C-12", "deal_id": top, "reaction": "down", "comment": "Great house, just bad timing for us this month."})
    after = api.get("/clients/C-12/recommendations").json()
    assert top in [d["deal_id"] for d in after["recommended"]]


def test_comment_changes_ranking(api):
    base = {d["deal_id"]: d["score"] for d in api.get("/clients/C-12/recommendations").json()["recommended"]}
    top = list(base)[0]
    api.post("/feedback", json={"client_id": "C-12", "deal_id": top, "reaction": "down", "comment": "Too close to the neighbors."})
    new = {d["deal_id"]: d["score"] for d in api.get("/clients/C-12/recommendations").json()["recommended"]}
    assert new != {k: base[k] for k in new}


def test_undecided_client_gets_market_suggestions(api):
    assert len(api.get("/clients/C-12/recommendations").json()["market_suggestions"]) == 3


def test_bad_input(api):
    assert api.get("/clients/C-99").status_code == 404
    assert api.post("/feedback", json={"client_id": "C-01", "deal_id": "D-999", "reaction": "up"}).status_code == 404
    assert api.post("/feedback", json={"client_id": "C-01", "deal_id": "D-101", "reaction": "meh"}).status_code == 422


def test_thumbs_up_saves_comment_and_marks_deal_liked(api):
    before = api.get("/clients/C-12/recommendations").json()
    deal_id = before["recommended"][0]["deal_id"]
    comment = "Likes the privacy and mountain views."
    response = api.post("/feedback", json={
        "client_id": "C-12", "deal_id": deal_id, "reaction": "up", "comment": comment
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["feedback"]["reaction"] == "up"
    assert payload["feedback"]["comment"] == comment

    after = api.get("/clients/C-12/recommendations").json()
    liked = next(d for d in after["recommended"] if d["deal_id"] == deal_id)
    assert liked["liked"] is True
    history = api.get("/clients/C-12").json()["feedback"]
    assert any(f["deal_id"] == deal_id and f["reaction"] == "up" and f["comment"] == comment for f in history)


def test_thumbs_down_saves_comment_and_moves_deal_to_passed(api):
    deal_id = api.get("/clients/C-12/recommendations").json()["recommended"][0]["deal_id"]
    comment = "Too close to the neighbors."
    response = api.post("/feedback", json={
        "client_id": "C-12", "deal_id": deal_id, "reaction": "down", "comment": comment
    })
    assert response.status_code == 200
    after = api.get("/clients/C-12/recommendations").json()
    assert deal_id not in [d["deal_id"] for d in after["recommended"]]
    passed = next(d for d in after["rejected_by_client"] if d["deal_id"] == deal_id)
    assert passed["comment"] == comment


def test_latest_feedback_reaction_and_comment_win(api):
    deal_id = api.get("/clients/C-12/recommendations").json()["recommended"][0]["deal_id"]
    api.post("/feedback", json={"client_id": "C-12", "deal_id": deal_id, "reaction": "down", "comment": "Not for us"})
    api.post("/feedback", json={"client_id": "C-12", "deal_id": deal_id, "reaction": "up", "comment": "We changed our mind; we like it"})
    after = api.get("/clients/C-12/recommendations").json()
    liked = next(d for d in after["recommended"] if d["deal_id"] == deal_id)
    assert liked["liked"] is True
    history = api.get("/clients/C-12").json()["feedback"]
    latest = [f for f in history if f["deal_id"] == deal_id][-1]
    assert latest["reaction"] == "up"
    assert latest["comment"] == "We changed our mind; we like it"
