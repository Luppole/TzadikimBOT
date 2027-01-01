"""The points of the team, in SQLite."""
import sqlite3
from contextlib import closing


class Points:
    def __init__(self, path):
        self.path = path
        with self._open() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS pointing_system(
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, points INTEGER)""")

    def _open(self):
        return _Connection(self.path)

    def add_player(self, name):
        """Returns False if there already is someone with that name."""
        with self._open() as db:
            if self._find(db, name):
                return False
            db.execute("INSERT INTO pointing_system (name, points) VALUES (?, 0)", (name,))
            return True

    def remove_player(self, name):
        with self._open() as db:
            return db.execute("DELETE FROM pointing_system WHERE name = ? COLLATE NOCASE",
                              (name,)).rowcount > 0

    def add(self, name, amount):
        """Returns the new total, or None if there is no such player."""
        with self._open() as db:
            player = self._find(db, name)
            if not player:
                return None
            db.execute("UPDATE pointing_system SET points = points + ? WHERE id = ?",
                       (amount, player[0]))
            return player[2] + amount

    def board(self):
        """[(name, points)], most points first."""
        with self._open() as db:
            return db.execute("SELECT name, points FROM pointing_system "
                              "ORDER BY points DESC, name").fetchall()

    def _find(self, db, name):
        return db.execute("SELECT id, name, points FROM pointing_system "
                          "WHERE name = ? COLLATE NOCASE", (name,)).fetchone()


class _Connection:
    """`with` on a sqlite3 connection commits but doesn't close. This does both."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.db = sqlite3.connect(self.path)
        return self.db

    def __exit__(self, kind, *_):
        with closing(self.db):
            if kind is None:
                self.db.commit()
