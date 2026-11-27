from app.store import Store
from app.service import Engine


def test_all_clients_partition_and_score():
    store = Store(':memory:')
    engine = Engine(store)
    for client in store.clients:
        result = engine.recommend(client['id'])
        groups = [result[k] for k in ('recommended', 'excluded', 'rejected_by_client')]
        ids = [d['deal_id'] for group in groups for d in group]
        assert len(ids) == len(set(ids)) == len(store.deals)
        for deal in groups[0]:
            assert abs(sum(deal['score_breakdown'].values()) - deal['score']) < 0.0003
        assert all(d['broken_rules'] for d in groups[1])
        assert sum(d['shortlist'] for d in groups[0]) <= 5


def test_feedback_survives_restart(tmp_path):
    path = str(tmp_path / 'feedback.db')
    store = Store(path)
    store.add_feedback('C-01', 'D-101', 'up', 'Persistence check')
    store.db.close()
    second = Store(path)
    assert any(f['comment'] == 'Persistence check' for f in second.history('C-01'))
    second.db.close()


def test_all_seed_data_in_database():
    store = Store(":memory:")
    for table, count in (("deals",45),("clients",15),("markets",14),("calls",20),("feedback",69)):
        assert store.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == count
    store.db.close()
