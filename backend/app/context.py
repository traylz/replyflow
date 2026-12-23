"""Context tools shared between the draft preview and incoming-mail worker."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Call:
    name: str
    arguments: dict


def search(db, connection_id, phrase):
    # Match literal input so punctuation in a subject does not act as a wildcard.
    needle = phrase.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    return db.many("""SELECT subject,body FROM messages WHERE connection_id=?
                      AND lower(subject) LIKE lower(?) ESCAPE '!'
                      ORDER BY received_at DESC,id LIMIT 4""", connection_id, "%" + needle + "%")


def thread(db, connection_id, key):
    return db.many("""SELECT subject,body FROM messages WHERE connection_id=?
                      AND thread_key=? ORDER BY received_at DESC,id LIMIT 4""",
                   connection_id, key)


def resolve(db, connection_id, calls):
    results = []
    for call in calls[:2]:
        args = call.arguments
        if call.name == "conversation":
            results.extend(thread(db, connection_id, args["thread"]))
        elif call.name == "search":
            target = connection_id
            if args.get("mailbox"):
                match = db.one("SELECT id FROM connections WHERE address=?", args["mailbox"])
                if not match:
                    continue
                target = match["id"]
            results.extend(search(db, target, args["phrase"]))
    return results
