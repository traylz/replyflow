"""Mailbox consent return and subscription renewal for the bridge sandbox."""
from dataclasses import dataclass
from secrets import token_urlsafe
from time import time

from . import accounts, outlook


@dataclass(frozen=True)
class Grant:
    address: str
    subscription: str
    ticket: str


class Partner:
    """Recorded responses for a personal account in the fictional directory."""

    def exchange(self, account):
        email = account["address"]
        return Grant(email, "inbox/" + email, "demo_" + token_urlsafe(24))

    def renew(self, connection):
        if connection["refresh_ticket"].startswith("demo_"):
            return "renewed"
        return "reconnect"


def start(db, owner):
    nonce = token_urlsafe(32)
    db.execute("""INSERT INTO consent_requests VALUES (?,?,?)
                  ON CONFLICT(owner_id) DO UPDATE SET state_digest=excluded.state_digest,
                  deadline=excluded.deadline""",
               accounts.fingerprint(nonce), owner, int(time()) + 300)
    return nonce


def finish(db, account, state, bridge):
    now = int(time())
    used = db.execute("""DELETE FROM consent_requests WHERE owner_id=?
                         AND state_digest=? AND deadline>?""",
                      account["id"], accounts.fingerprint(state), now)
    if not used.rowcount:
        return False
    grant = bridge.exchange(account)
    if grant.address.lower() != account["address"]:
        return False
    cid = outlook.connect(db, account, grant)
    record(db, cid, now)
    return True


def record(db, cid, now):
    db.execute("""INSERT INTO grant_state VALUES (?,'active',?,?,?)
                  ON CONFLICT(connection_id) DO UPDATE SET status='active',
                  renew_at=excluded.renew_at, valid_until=excluded.valid_until,
                  last_attempt=excluded.last_attempt""",
               cid, now + 2 * 86400, now + 3 * 86400, now)


def available(db, cid):
    row = db.one("""SELECT status,valid_until FROM grant_state
                    WHERE connection_id=?""", cid)
    return bool(row and row["status"] == "active" and row["valid_until"] > int(time()))


def renew_due(db, bridge, now):
    counts = {"renewed": 0, "deferred": 0, "reconnect": 0}
    rows = db.many("""SELECT c.*,g.valid_until FROM grant_state g JOIN connections c
                      ON c.id=g.connection_id WHERE g.status='active' AND g.renew_at<=?
                      ORDER BY g.renew_at,c.id LIMIT 100""", now)
    for conn in rows:
        cid = conn["id"]
        try:
            answer = bridge.renew(conn)
        except TimeoutError:
            answer = "retry"
        if answer == "renewed":
            record(db, cid, now)
            counts["renewed"] += 1
        elif answer == "retry" and now < conn["valid_until"]:
            db.execute("UPDATE grant_state SET renew_at=?,last_attempt=? WHERE connection_id=?",
                       min(now + 900, conn["valid_until"]), now, cid)
            counts["deferred"] += 1
        else:
            db.execute("""UPDATE grant_state SET status='reconnect',last_attempt=?
                          WHERE connection_id=?""", now, cid)
            db.execute("UPDATE preferences SET enabled=0 WHERE owner_id=?", conn["owner_id"])
            counts["reconnect"] += 1
    return counts
