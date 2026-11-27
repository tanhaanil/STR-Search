"""SQLite storage seeded from all five original JSON datasets."""
import json, os, sqlite3, datetime as dt
from threading import RLock
from pathlib import Path

DATA = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parent.parent / "data"))


def load(name: str):
    return json.loads((DATA / name).read_text())


class Store:
    def __init__(self, db_path: str | None = None):
        self.lock = RLock()
        self.db = sqlite3.connect(db_path or os.environ.get("FEEDBACK_DB", ":memory:"), check_same_thread=False)
        # Preserve original record IDs and source fields; seed immutable snapshots into SQLite.
        for table, filename in (("deals", "deals.json"), ("clients", "clients.json"),
                                ("markets", "markets.json"), ("calls", "call_summaries.json")):
            self.db.execute(f"CREATE TABLE IF NOT EXISTS {table}(seed_order INTEGER PRIMARY KEY, record_id TEXT, payload TEXT NOT NULL)")
            with self.db:
                if not self.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]:
                    self.db.executemany(f"INSERT INTO {table} VALUES(?,?,?)", [
                        (i, r.get("id", r.get("client_id")), json.dumps(r)) for i, r in enumerate(load(filename))])
            setattr(self, table, [json.loads(row[0]) for row in self.db.execute(f"SELECT payload FROM {table} ORDER BY seed_order")])
        self.deals_by_id = {d["id"]: d for d in self.deals}
        self.clients_by_id = {c["id"]: c for c in self.clients}
        self.db.execute("""CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id TEXT, deal_id TEXT, reaction TEXT, comment TEXT, created_at TEXT)""")
        if self.db.execute("SELECT COUNT(*) FROM feedback").fetchone()[0] == 0:
            for f in sorted(load("feedback.json"), key=lambda x: x["created_at"]):
                self.db.execute("INSERT INTO feedback(client_id,deal_id,reaction,comment,created_at) VALUES(?,?,?,?,?)",
                                (f["client_id"], f["deal_id"], f["reaction"], f.get("comment") or "", f["created_at"]))
            self.db.commit()

    def add_feedback(self, client_id, deal_id, reaction, comment):
        now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")
        with self.lock, self.db:
            cur = self.db.execute("INSERT INTO feedback(client_id,deal_id,reaction,comment,created_at) VALUES(?,?,?,?,?)",
                                  (client_id, deal_id, reaction, comment or "", now))
            feedback_id = cur.lastrowid
        return {"id": feedback_id, "client_id": client_id, "deal_id": deal_id,
                "reaction": reaction, "comment": comment or "", "created_at": now}

    def history(self, client_id):
        with self.lock:
            rows = self.db.execute("SELECT client_id,deal_id,reaction,comment,created_at FROM feedback "
                               "WHERE client_id=? ORDER BY created_at,id", (client_id,)).fetchall()
        return [dict(zip(("client_id", "deal_id", "reaction", "comment", "created_at"), r)) for r in rows]

    def latest(self, client_id):
        """Latest reaction per deal wins (handles duplicates and changed minds)."""
        out = {}
        for f in self.history(client_id):
            out[f["deal_id"]] = f
        return list(out.values())

    def client_calls(self, client_id):
        return sorted([c for c in self.calls if c["client_id"] == client_id], key=lambda c: c["call_date"])
