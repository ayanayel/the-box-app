import sqlite3
from pathlib import Path


class Store:
    def __init__(self):
        folder = Path.home() / ".pixelverse"
        folder.mkdir(exist_ok=True)
        self.folder = folder
        shared = folder / "shared.db"
        self.db = sqlite3.connect(shared if shared.exists() else folder / "library.db")
        self.db.execute("CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY, kind TEXT,"
                        " title TEXT, url TEXT, added TEXT DEFAULT CURRENT_DATE, done_at TEXT)")

    def items(self, kind, text=""):
        where, args = ("done_at IS NOT NULL", []) if kind == "completed" else ("kind=?", [kind])
        if kind == "shows":  # also show entries that newer builds renamed
            where, args = "kind IN ('shows','tv','anime')", []
        return self.db.execute(f"SELECT id,title,url,added,done_at FROM items WHERE {where}"
                               " AND title LIKE ? ORDER BY id DESC", args + [f"%{text}%"]).fetchall()

    def activity(self):
        """Read only: {date: (titles added, titles completed)}."""
        days = {}
        for title, added, done in self.db.execute("SELECT title,added,done_at FROM items"):
            for index, date in enumerate((added, done)):
                if date:
                    days.setdefault(date[:10], ([], []))[index].append(title)
        return days

    def run(self, sql, *args):
        with self.db:
            self.db.execute(sql, args)
