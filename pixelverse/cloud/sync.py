"""Offline-first: the app reads shared.db; dirty rows are pushed, then everything is pulled."""
import sqlite3, uuid

from .client import CloudError

FIELDS = ("kind", "title", "url", "added", "done_at")
TRIGGERS = """
CREATE TABLE IF NOT EXISTS gone(uid TEXT PRIMARY KEY, rev INTEGER);
CREATE TRIGGER IF NOT EXISTS t_add AFTER INSERT ON items WHEN NEW.uid IS NULL BEGIN
  UPDATE items SET uid=lower(hex(randomblob(16))), dirty=1 WHERE id=NEW.id; END;
CREATE TRIGGER IF NOT EXISTS t_edit AFTER UPDATE OF kind,title,url,added,done_at ON items BEGIN
  UPDATE items SET dirty=dirty+1 WHERE id=NEW.id; END;
CREATE TRIGGER IF NOT EXISTS t_del AFTER DELETE ON items WHEN OLD.uid IS NOT NULL BEGIN
  INSERT OR REPLACE INTO gone VALUES(OLD.uid, OLD.rev); END;
"""


def prepare(folder):
    """Copy library.db to shared.db once. The original is never changed."""
    target = folder / "shared.db"
    if target.exists():
        return target
    marker = folder / "install_id"
    if not marker.exists():
        marker.write_text(uuid.uuid4().hex)
    temp = folder / "shared.tmp"
    temp.unlink(missing_ok=True)
    source, db = sqlite3.connect(folder / "library.db"), sqlite3.connect(temp)
    source.backup(db)
    source.close()
    with db:
        for column in ("uid TEXT", "rev INTEGER DEFAULT 0", "dirty INTEGER DEFAULT 0"):
            db.execute(f"ALTER TABLE items ADD COLUMN {column}")
        space = uuid.UUID(marker.read_text())
        for row in db.execute("SELECT id,added,title FROM items").fetchall():
            db.execute("UPDATE items SET uid=?, dirty=1 WHERE id=?", (str(uuid.uuid5(space, str(row))), row[0]))
    db.executescript(TRIGGERS)
    db.close()
    temp.rename(target)
    return target


def snapshot(db):
    cols = ",".join(("uid", "rev", "dirty") + FIELDS)
    rows = db.execute(f"SELECT {cols} FROM items WHERE dirty>0").fetchall()
    names = ("uid", "rev", "dirty") + FIELDS
    return [dict(zip(names, r)) for r in rows], db.execute("SELECT uid,rev FROM gone").fetchall()


def exchange(cloud, pending):
    """Network only, safe in a worker thread."""
    changed, gone = pending
    sent, returned = set(), "return=representation"
    for row in changed:
        body = {f: row[f] for f in FIELDS}
        if row["rev"]:
            result = cloud.rest(f"items?id=eq.{row['uid']}&version=eq.{row['rev']}&deleted=is.false",
                                body, "PATCH", returned)
        else:
            result = cloud.rest("items?on_conflict=id", {"id": row["uid"], **body}, "POST",
                                "resolution=ignore-duplicates," + returned)
        if result:
            sent.add(row["uid"])
    for uid, rev in gone:
        if cloud.rest(f"items?id=eq.{uid}&version=eq.{rev}", {"deleted": True}, "PATCH", returned):
            sent.add(uid)
    remote, start = [], 0
    while True:
        page = cloud.rest(f"items?select=*&order=id&limit=1000&offset={start}")
        remote += page
        start += 1000
        if len(page) < 1000:
            return pending, sent, {r["id"]: r for r in remote}


def apply(db, result):
    """Returns (changed anything, number of conflicts)."""
    (changed, gone), sent, remote = result
    before, conflicts = db.total_changes, 0
    with db:
        for row in changed:
            server = remote.get(row["uid"])
            if not server:
                raise CloudError("The server did not keep a change. Nothing was discarded.")
            same = all(server[f] == row[f] for f in FIELDS) and not server["deleted"]
            if not same and row["uid"] not in sent and (row["rev"] or not server["deleted"]):
                conflicts += 1  # keep my version as a copy, never drop it
                db.execute("INSERT INTO items(kind,title,url,added,done_at) VALUES(?,?,?,?,?)",
                           [row["kind"], row["title"] + " (my edit)", row["url"], row["added"], row["done_at"]])
            db.execute("UPDATE items SET rev=?, dirty=CASE WHEN dirty=? THEN 0 ELSE dirty END WHERE uid=?",
                       (0 if same is False and row["uid"] not in sent else server["version"],
                        row["dirty"], row["uid"]))
        for uid, _ in gone:
            conflicts += uid not in sent
            db.execute("DELETE FROM gone WHERE uid=?", (uid,))
        for uid, server in remote.items():
            local = db.execute("SELECT rev,dirty FROM items WHERE uid=?", (uid,)).fetchone()
            values = [server[f] for f in FIELDS]
            if server["deleted"]:
                if local and not local[1]:
                    db.execute("DELETE FROM items WHERE uid=?", (uid,))
                    db.execute("DELETE FROM gone WHERE uid=?", (uid,))
            elif not local:
                if not db.execute("SELECT 1 FROM gone WHERE uid=?", (uid,)).fetchone():
                    db.execute("INSERT INTO items(kind,title,url,added,done_at,uid,rev) VALUES(?,?,?,?,?,?,?)",
                               values + [uid, server["version"]])
            elif not local[1] and local[0] != server["version"]:
                db.execute("UPDATE items SET kind=?,title=?,url=?,added=?,done_at=?,rev=? WHERE uid=?",
                           values + [server["version"], uid])
                db.execute("UPDATE items SET dirty=0 WHERE uid=?", (uid,))
    return db.total_changes != before, conflicts
