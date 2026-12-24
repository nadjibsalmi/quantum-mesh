"""Bounded SQLite store-and-forward queue; payload encryption at rest is not provided."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import sqlite3
import time
import uuid
from pathlib import Path

from .protocol import Packet


class MessageStore:
    def __init__(self, path: str | Path, *, max_bytes: int = 64 * 1024 * 1024,
                 max_messages: int = 10_000) -> None:
        if max_bytes <= 0 or max_messages <= 0:
            raise ValueError("storage limits must be positive")
        self._memory = str(path) == ":memory:"
        self.path = (f"file:quantum_mesh_{uuid.uuid4().hex}?mode=memory&cache=shared"
                     if self._memory else str(path))
        self._anchor = (sqlite3.connect(self.path, uri=True, timeout=5)
                        if self._memory else None)
        self.max_bytes = max_bytes
        self.max_messages = max_messages
        with self._connect() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    dst TEXT NOT NULL,
                    payload BLOB NOT NULL,
                    expires REAL NOT NULL,
                    priority INTEGER NOT NULL,
                    source TEXT NOT NULL DEFAULT '',
                    created REAL NOT NULL DEFAULT 0,
                    hop_limit INTEGER NOT NULL DEFAULT 16,
                    auth_tag BLOB NOT NULL DEFAULT X''
                )"""
            )
            columns = {row[1] for row in db.execute("PRAGMA table_info(messages)")}
            migrations = {
                "source": "TEXT NOT NULL DEFAULT ''",
                "created": "REAL NOT NULL DEFAULT 0",
                "hop_limit": "INTEGER NOT NULL DEFAULT 16",
                "auth_tag": "BLOB NOT NULL DEFAULT X''",
            }
            for name, declaration in migrations.items():
                if name not in columns:
                    db.execute(f"ALTER TABLE messages ADD COLUMN {name} {declaration}")
            db.execute(
                "CREATE INDEX IF NOT EXISTS messages_order ON messages(priority DESC, expires)"
            )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=5, uri=self._memory)
        try:
            if not self._memory:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("PRAGMA busy_timeout=5000")
            with db:
                yield db
        finally:
            db.close()

    def close(self) -> None:
        """Release the anchor connection used to keep an in-memory queue alive."""
        if self._anchor is not None:
            self._anchor.close()
            self._anchor = None

    def _has_capacity(self, db: sqlite3.Connection, payload_size: int) -> bool:
        count, used = db.execute(
            "SELECT COUNT(*), COALESCE(SUM(length(payload)), 0) FROM messages"
        ).fetchone()
        return count < self.max_messages and used + payload_size <= self.max_bytes

    def enqueue(self, packet_id: str, destination: str, payload: bytes,
                expires: float, priority: int = 0, *, now: float | None = None) -> bool:
        instant = time.time() if now is None else now
        if (not packet_id or not destination or not 0 <= priority <= 7
                or expires <= instant or len(payload) > self.max_bytes):
            return False
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM messages WHERE expires <= ?", (instant,))
            if not self._has_capacity(db, len(payload)):
                return False
            try:
                db.execute(
                    """INSERT INTO messages (id, dst, payload, expires, priority)
                       VALUES (?, ?, ?, ?, ?)""",
                    (packet_id, destination, sqlite3.Binary(payload), expires, priority),
                )
            except sqlite3.IntegrityError:
                return False
        return True

    def enqueue_packet(self, packet: Packet, *, now: float | None = None) -> bool:
        instant = time.time() if now is None else now
        try:
            packet.validate(now=instant)
        except ValueError:
            return False
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM messages WHERE expires <= ?", (instant,))
            if not self._has_capacity(db, len(packet.payload)):
                return False
            try:
                db.execute(
                    """INSERT INTO messages
                       (id, dst, payload, expires, priority, source, created, hop_limit, auth_tag)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (packet.packet_id, packet.destination, sqlite3.Binary(packet.payload),
                     packet.expires_at, packet.priority, packet.source, packet.created_at,
                     packet.hop_limit, sqlite3.Binary(packet.auth_tag)),
                )
            except sqlite3.IntegrityError:
                return False
        return True

    def pending(self, destination: str, *, now: float | None = None
                ) -> list[tuple[str, bytes, float]]:
        instant = time.time() if now is None else now
        with self._connect() as db:
            db.execute("DELETE FROM messages WHERE expires <= ?", (instant,))
            rows = db.execute(
                """SELECT id, payload, expires FROM messages WHERE dst = ?
                   ORDER BY priority DESC, expires, id""",
                (destination,),
            ).fetchall()
        return [(row[0], bytes(row[1]), row[2]) for row in rows]

    def pending_packets(self, destination: str, *, now: float | None = None
                        ) -> list[Packet]:
        instant = time.time() if now is None else now
        with self._connect() as db:
            db.execute("DELETE FROM messages WHERE expires <= ?", (instant,))
            rows = db.execute(
                """SELECT id, source, dst, created, expires, hop_limit, payload,
                          priority, auth_tag
                   FROM messages WHERE dst = ? ORDER BY priority DESC, expires, id""",
                (destination,),
            ).fetchall()
        packets = []
        for row in rows:
            if not row[1]:
                continue
            packet = Packet(row[0], row[1], row[2], row[3], row[4], row[5],
                            bytes(row[6]), row[7], bytes(row[8]))
            try:
                packet.validate(now=instant)
            except ValueError:
                continue
            packets.append(packet)
        return packets

    def acknowledge(self, packet_id: str) -> bool:
        with self._connect() as db:
            cur = db.execute("DELETE FROM messages WHERE id = ?", (packet_id,))
        return cur.rowcount == 1
