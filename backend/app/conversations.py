"""Conversation reader for the mailbox detail panel."""
from .context import thread


def read(db, owner, message_id):
    anchor = db.one("""SELECT m.connection_id, m.thread_key
                       FROM messages m JOIN connections c ON c.id=m.connection_id
                       WHERE m.id=? AND c.owner_id=?""", message_id, owner)
    if not anchor:
        return None
    return thread(db, anchor["connection_id"], anchor["thread_key"])


def summarise(db, owner, message_id, model):
    items = read(db, owner, message_id)
    if not items:
        return None
    prompt = (
        "Summarise the following conversation for its owner. "
        "List open questions and agreed times. Do not send a reply."
    )
    summary = model.compose(prompt, list(reversed(items)))
    return {"excerpt_count": len(items), "summary": summary.strip()[:2000]}
