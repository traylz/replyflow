"""Inbox for replies that need the owner's decision."""
from time import time
from . import consent, outlook, rules
from .database import new_id


def propose(db, source, text, days):
    now = int(time())
    db.execute("""INSERT INTO drafts VALUES (?,?,?,'pending',?,?)
                  ON CONFLICT(message_id) DO NOTHING""",
               new_id(), source["id"], text, now, now + days * 86400)


def pending(db, owner):
    return db.many("""SELECT d.id,d.proposed,d.valid_until,m.subject,m.sender,m.id AS message_id
                      FROM drafts d JOIN messages m ON m.id=d.message_id
                      JOIN connections c ON c.id=m.connection_id
                      WHERE c.owner_id=? AND d.decision='pending' AND d.valid_until>?
                      ORDER BY d.created_at DESC,d.id LIMIT 50""", owner, int(time()))


def decide(db, owner, draft_id, approve):
    now = int(time())
    draft = db.one("""SELECT d.id,d.message_id,d.proposed,m.sender,m.connection_id
                      FROM drafts d JOIN messages m ON m.id=d.message_id
                      JOIN connections c ON c.id=m.connection_id
                      WHERE c.owner_id=? AND d.id=? AND d.decision='pending' AND d.valid_until>?""",
                   owner, draft_id, now)
    if not draft:
        return None
    if approve and not consent.available(db, draft["connection_id"]):
        return "reconnect"
    if approve and draft["sender"].lower() in rules.read(db, owner).muted:
        return "muted"
    state = "sent" if approve else "dismissed"
    updated = db.execute("""UPDATE drafts SET decision=? WHERE id=? AND decision='pending'
                            AND valid_until>?""", state, draft_id, now)
    if not updated.rowcount:
        return None
    if approve:
        connection = db.one("SELECT * FROM connections WHERE id=? AND owner_id=?",
                            draft["connection_id"], owner)
        message = db.one("SELECT * FROM messages WHERE id=? AND connection_id=?",
                         draft["message_id"], connection["id"])
        outlook.deliver(db, connection, message, draft["proposed"])
    return state
