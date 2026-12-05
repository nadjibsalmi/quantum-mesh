"""Bounded SQLite store-and-forward queue; payload encryption at rest is not provided."""

import sqlite3
import time
from pathlib import Path


class MessageStore:
    def __init__(self, path: str | Path, *, max_bytes: int = 64 * 1024 * 1024) -> None:
        self.path = str(path)
        self.max_bytes = max_bytes
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS messages (id TEXT PRIMARY KEY, dst TEXT NOT NULL, payload BLOB NOT NULL, expires REAL NOT NULL, priority INTEGER NOT NULL)")
            db.execute("CREATE INDEX IF NOT EXISTS messages_order ON messages(priority DESC, expires)")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA journal_mode=WAL")
        return db

    def enqueue(self, packet_id: str, destination: str, payload: bytes, expires: float,
                priority: int = 0, *, now: float | None = None) -> bool:
        instant = time.time() if now is None else now
        if expires <= instant or len(payload) > self.max_bytes:
            return False
        with self._connect() as db:
            db.execute("DELETE FROM messages WHERE expires <= ?", (instant,))
            size = db.execute("SELECT COALESCE(SUM(length(payload)), 0) FROM messages").fetchone()[0]
            if size + len(payload) > self.max_bytes:
                return False
            try:
                db.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?)",
                           (packet_id, destination, sqlite3.Binary(payload), expires, priority))
            except sqlite3.IntegrityError:
                return False
        return True

    def pending(self, destination: str, *, now: float | None = None) -> list[tuple[str, bytes, float]]:
        instant = time.time() if now is None else now
        with self._connect() as db:
            db.execute("DELETE FROM messages WHERE expires <= ?", (instant,))
            rows = db.execute("SELECT id, payload, expires FROM messages WHERE dst=? ORDER BY priority DESC, expires", (destination,)).fetchall()
        return [(row[0], bytes(row[1]), row[2]) for row in rows]

    def acknowledge(self, packet_id: str) -> bool:
        with self._connect() as db:
            cur = db.execute("DELETE FROM messages WHERE id=?", (packet_id,))
        return cur.rowcount == 1
