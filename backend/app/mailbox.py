"""Dashboard read models. The owner key comes from the dashboard session."""
from time import time
from .database import new_id


def settings(db, owner):
    return db.one("""SELECT p.enabled,p.instructions,c.address AS mailbox
                     FROM preferences p LEFT JOIN connections c ON p.owner_id=c.owner_id
                     WHERE p.owner_id=?""", owner)


def save_settings(db, owner, instructions, enabled):
    db.execute("UPDATE preferences SET instructions=?, enabled=? WHERE owner_id=?",
               instructions, int(enabled), owner)


def history(db, owner):
    return db.many("""SELECT m.id,m.sender,m.subject,m.received_at,COUNT(r.id) AS replies
                      FROM messages m JOIN connections c ON c.id=m.connection_id
                      LEFT JOIN replies r ON r.message_id=m.id WHERE c.owner_id=?
                      GROUP BY m.id,m.sender,m.subject,m.received_at
                      ORDER BY m.received_at DESC,m.id LIMIT 50""", owner)


def detail(db, owner, message_id):
    item = db.one("""SELECT m.id,m.subject,m.sender,m.body,m.received_at
                     FROM messages m JOIN connections c ON c.id=m.connection_id
                     WHERE m.id=? AND c.owner_id=?""", message_id, owner)
    if item:
        item["replies"] = db.many("""SELECT destination,content,status FROM replies
                                    WHERE message_id=? ORDER BY created_at""", message_id)
    return item


def record(db, connection_id, event):
    letter = event.message
    db.execute("""INSERT INTO messages VALUES (?,?,?,?,?,?,?,?)
                   ON CONFLICT(connection_id,provider_id) DO NOTHING""",
               new_id(), connection_id, letter.id, letter.thread, letter.sender,
               letter.subject, letter.body, int(time()))
    return db.one("SELECT id FROM messages WHERE connection_id=? AND provider_id=?",
                  connection_id, letter.id)["id"]
