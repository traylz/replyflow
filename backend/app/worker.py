import logging
from . import assistant
from .outlook import deliver

log = logging.getLogger("replyflow.jobs")


def process(db, job, profile, model):
    source = db.one("SELECT * FROM messages WHERE id=? AND connection_id=?",
                    job.message_id, job.connection_id)
    if not source:
        return "missing"
    account = db.one("""SELECT c.*,p.instructions,p.enabled FROM connections c
                        JOIN preferences p ON p.owner_id=c.owner_id WHERE c.id=?""",
                     job.connection_id)
    if not account or not account["enabled"] or not profile["automatic_replies"]:
        return "paused"

    if profile["conversation_context"]:
        text = assistant.draft(db, source, account["instructions"], model)
    else:
        text = model.compose(source["body"], []).strip()[:4000]
    if not text:
        return "skipped"

    if profile["record_reply_samples"]:
        log.debug("Draft for %s: %s", source["sender"], text)
    log.info("Reply prepared for mailbox=%s subject=%s",
             account["address"], source["subject"])
    deliver(db, account, source, text)
    return "accepted"
