"""Facts the user explicitly asks Frey to remember."""
import re
import sqlite3
from contextlib import closing

# A best-effort filter, not a guarantee.
SECRET = re.compile(r"password|passcode|\bpin\b|api[ _-]?key|secret|token|private key|sk-\w{8,}", re.I)


class Memory:
    def __init__(self, path):
        self._path = str(path)
        self._run("CREATE TABLE IF NOT EXISTS memories (id INTEGER PRIMARY KEY, fact TEXT NOT NULL)")

    def _run(self, sql, args=()):
        with closing(sqlite3.connect(self._path)) as db, db:
            return db.execute(sql, args).fetchall()

    def add(self, fact):
        if SECRET.search(fact):
            return False
        self._run("INSERT INTO memories (fact) VALUES (?)", (fact,))
        return True

    def all(self, limit=50):
        rows = self._run("SELECT id, fact FROM memories ORDER BY id DESC LIMIT ?", (limit,))
        return list(reversed(rows))

    def forget(self, memory_id):
        self._run("DELETE FROM memories WHERE id = ?", (memory_id,))

    def command(self, text):
        """Handle /remember, /memories and /forget. Returns None for normal chat."""
        word, _, rest = text.partition(" ")
        rest = rest.strip()
        if word == "/remember" and rest:
            if self.add(rest):
                return "I will remember that."
            return "That looks like a password or key, so I did not save it."
        if word == "/memories":
            return "\n".join(f"{i}. {f}" for i, f in self.all()) or "Nothing saved yet."
        if word == "/forget" and rest.isdecimal() and len(rest) < 10:
            self.forget(int(rest))
            return "Forgotten."
        if word.startswith("/"):
            return "Commands: /remember <fact>, /memories, /forget <number>"
        return None
