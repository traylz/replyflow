"""Mailbox resync, owner-requested removal and the nightly retention task."""
from time import time
from . import mailbox, rules


def resync(db, owner, page, cursor):
    connection = db.one("SELECT id FROM connections WHERE owner_id=?", owner)
    if not connection:
        return None
    cid = connection["id"]
    # Historical pages populate search and activity without scheduling replies.
    ids = [mailbox.record(db, cid, letter) for letter in page]
    db.execute("""INSERT INTO sync_state VALUES (?,?,?)
                  ON CONFLICT(connection_id) DO UPDATE
                  SET page_token=excluded.page_token,last_synced=excluded.last_synced""",
               cid, cursor, int(time()))
    return len(set(ids))


def remove_items(db, cid, before=None):
    clause = "connection_id=?"
    params = [cid]
    if before is not None:
        clause += " AND received_at<?"
        params.append(before)
    ids = "SELECT id FROM messages WHERE " + clause
    db.execute("DELETE FROM replies WHERE message_id IN (" + ids + ")", *params)
    db.execute("DELETE FROM deliveries WHERE message_id IN (" + ids + ")", *params)
    return db.execute("DELETE FROM messages WHERE " + clause, *params).rowcount


def disconnect(db, owner):
    db.execute("DELETE FROM consent_requests WHERE owner_id=?", owner)
    conn = db.one("SELECT id FROM connections WHERE owner_id=?", owner)
    if conn:
        remove_items(db, conn["id"])
        db.execute("DELETE FROM connections WHERE id=?", conn["id"])
    db.execute("UPDATE preferences SET enabled=0 WHERE owner_id=?", owner)


def sweep(db, now=None):
    timestamp = int(time()) if now is None else now
    db.execute("""UPDATE drafts SET decision='expired'
                  WHERE decision='pending' AND valid_until<=?""", timestamp)
    removed = 0
    for conn in db.many("SELECT id,owner_id FROM connections"):
        days = rules.read(db, conn["owner_id"]).keep_days
        removed += remove_items(db, conn["id"], timestamp - days * 86400)
    return removed
