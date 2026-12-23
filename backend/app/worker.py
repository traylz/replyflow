import logging
from . import assistant, consent, review, rules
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

    if not consent.available(db, job.connection_id):
        return "reconnect"
    options = rules.read(db, account["owner_id"])
    if source["sender"].lower() in options.muted:
        return "muted"
    if profile["conversation_context"]:
        text = assistant.draft(db, source, account["instructions"], model)
    else:
        text = model.compose(source["body"], []).strip()[:4000]
    text = rules.finish(text, options)
    if not text:
        return "skipped"

    if profile["record_reply_samples"]:
        log.debug("Draft for %s: %s", source["sender"], text)
    log.info("Reply prepared for mailbox=%s subject=%s",
             account["address"], source["subject"])
    if options.delivery == "review":
        review.propose(db, source, text, profile["max_review_days"])
        return "pending"
    deliver(db, account, source, text)
    return "accepted"
