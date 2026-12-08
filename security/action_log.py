"""History of what SAGE did. Message text is never logged."""
import sqlite3
from contextlib import closing


class ActionLog:
    def __init__(self, path):
        self._path = str(path)
        self._run(
            "CREATE TABLE IF NOT EXISTS actions (id INTEGER PRIMARY KEY,"
            "action TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP)"
        )

    def _run(self, sql, args=()):
        with closing(sqlite3.connect(self._path)) as db, db:
            return db.execute(sql, args).fetchall()

    def record(self, action):
        self._run("INSERT INTO actions (action) VALUES (?)", (action,))

    def recent(self, limit=20):
        rows = self._run(
            "SELECT action, created FROM actions ORDER BY id DESC LIMIT ?", (limit,)
        )
        return [{"action": a, "created": c} for a, c in rows]
