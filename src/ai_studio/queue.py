"""SQLite content queue with an enforced status workflow.

planned -> generated -> qc_passed -> edited -> captioned -> approved -> published
(any state can move to `rejected`)
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

FLOW = ["planned", "generated", "qc_passed", "edited", "captioned", "approved", "published"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT, category TEXT, location TEXT, outfit TEXT, movement TEXT, prompt TEXT,
    status TEXT NOT NULL DEFAULT 'planned',
    video_path TEXT, edited_path TEXT, audio_path TEXT, caption TEXT,
    ig_media_id TEXT, notes TEXT,
    created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS insights (
    item_id INTEGER, fetched_at TEXT, metric TEXT, value REAL
);
"""


class WorkflowError(RuntimeError):
    pass


class Queue:
    def __init__(self, db_path: str | Path):
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def add(self, **fields) -> int:
        now = datetime.now().isoformat(timespec="seconds")
        fields.update(status="planned", created_at=now, updated_at=now)
        cols = ", ".join(fields)
        qs = ", ".join("?" for _ in fields)
        cur = self.conn.execute(f"INSERT INTO items ({cols}) VALUES ({qs})", list(fields.values()))
        self.conn.commit()
        return cur.lastrowid

    def get(self, item_id: int) -> sqlite3.Row:
        row = self.conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
        if row is None:
            raise WorkflowError(f"No item with id {item_id}")
        return row

    def all(self, status: str | None = None) -> list[sqlite3.Row]:
        if status:
            return self.conn.execute("SELECT * FROM items WHERE status=? ORDER BY day", (status,)).fetchall()
        return self.conn.execute("SELECT * FROM items ORDER BY day, id").fetchall()

    def advance(self, item_id: int, new_status: str, **fields) -> None:
        current = self.get(item_id)["status"]
        if new_status != "rejected":
            if current not in FLOW or new_status not in FLOW:
                raise WorkflowError(f"Cannot move {current} -> {new_status}")
            if FLOW.index(new_status) != FLOW.index(current) + 1:
                nxt = FLOW[FLOW.index(current) + 1] if current != "published" else "none"
                raise WorkflowError(
                    f"Item {item_id} is '{current}'; next step is '{nxt}', not '{new_status}'.")
        fields.update(status=new_status, updated_at=datetime.now().isoformat(timespec="seconds"))
        sets = ", ".join(f"{k}=?" for k in fields)
        self.conn.execute(f"UPDATE items SET {sets} WHERE id=?", [*fields.values(), item_id])
        self.conn.commit()

    def update(self, item_id: int, **fields) -> None:
        sets = ", ".join(f"{k}=?" for k in fields)
        self.conn.execute(f"UPDATE items SET {sets} WHERE id=?", [*fields.values(), item_id])
        self.conn.commit()

    def record_insight(self, item_id: int, metric: str, value: float) -> None:
        self.conn.execute("INSERT INTO insights VALUES (?, ?, ?, ?)",
                          (item_id, datetime.now().isoformat(timespec="seconds"), metric, value))
        self.conn.commit()
