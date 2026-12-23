"""Two-pass planning and drafting. The model port is replaced by a local recording."""
from .context import resolve

TOOLS = {
    "conversation": {
        "type": "object", "required": ["thread"], "additionalProperties": False,
        "properties": {"thread": {"type": "string"}}
    },
    "search": {
        "type": "object", "required": ["phrase"], "additionalProperties": False,
        "properties": {
            "phrase": {"type": "string"},
            "mailbox": {"type": "string", "description": "Address to search. Defaults to active inbox."}
        }
    },
}


def draft(db, message, instructions, model):
    prompt = (
        "You are the mailbox owner's email assistant. Respond as the owner.\n"
        f"Preferences: {instructions}\n"
        f"Conversation: {message['thread_key']}\n"
        f"From: {message['sender']}\nSubject: {message['subject']}\n"
        f"{message['body']}\n"
        "Use prior correspondence when it helps. Return just the reply."
    )
    calls = model.plan(prompt, TOOLS)
    context = resolve(db, message["connection_id"], calls)
    return model.compose(prompt, context).strip()[:4000]
