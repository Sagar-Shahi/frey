"""Conversation history in SQLite (all queries are parameterized)."""
import sqlite3
from contextlib import closing


class Conversation:
    def __init__(self, path):
        self._path = str(path)
        self._run(
            "CREATE TABLE IF NOT EXISTS messages ("
            "id INTEGER PRIMARY KEY, role TEXT NOT NULL, content TEXT NOT NULL,"
            "created TEXT DEFAULT CURRENT_TIMESTAMP)"
        )

    def _run(self, sql, args=()):
        with closing(sqlite3.connect(self._path)) as db, db:
            return db.execute(sql, args).fetchall()

    def add(self, role, content):
        self._run("INSERT INTO messages (role, content) VALUES (?, ?)", (role, content))

    def recent(self, limit):
        rows = self._run(
            "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?", (limit,)
        )
        return [{"role": r, "content": c} for r, c in reversed(rows)]

    def clear(self):
        self._run("DELETE FROM messages")
