"""Accept a normalized notification and hand a message reference to the queue."""
from dataclasses import dataclass
from . import mailbox


@dataclass(frozen=True)
class Job:
    message_id: str
    connection_id: str


def accept(db, event):
    connection = db.one("SELECT id FROM connections WHERE subscription=?",
                        event.subscription)
    if not connection:
        return None

    cid = connection["id"]
    mid = mailbox.record(db, cid, event.message)
    receipt = db.execute("""INSERT INTO deliveries VALUES (?,?,?)
                            ON CONFLICT(connection_id,delivery_id) DO NOTHING""",
                         cid, event.delivery_id, mid)
    if receipt.rowcount:
        return Job(mid, cid)
    return None
