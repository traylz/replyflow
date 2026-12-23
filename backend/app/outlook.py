"""Local contract double for the managed Outlook mail bridge. No network I/O."""
from time import time
from pydantic import BaseModel, ConfigDict, Field
from .database import new_id

ADDRESS = r"^[a-zA-Z0-9._+-]{1,60}@[a-zA-Z0-9.-]{1,90}\.example$"


class Letter(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str = Field(min_length=1, max_length=128)
    thread: str = Field(min_length=1, max_length=128)
    sender: str = Field(pattern=ADDRESS)
    subject: str = Field(max_length=250)
    body: str = Field(max_length=16000)


class Delivery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    delivery_id: str = Field(min_length=1, max_length=128)
    subscription: str = Field(min_length=1, max_length=200)
    message: Letter


def connect(db, account, grant):
    """Emulate a successful consent return for the signed-in fixture identity."""
    address = account["address"]
    db.execute("""INSERT INTO connections VALUES (?,?,?,?,?)
                  ON CONFLICT(owner_id) DO UPDATE SET refresh_ticket=excluded.refresh_ticket""",
               new_id(), account["id"], address, grant.subscription, grant.ticket)
    return db.one("SELECT id FROM connections WHERE owner_id=?", account["id"])["id"]


def deliver(db, connection, message, text):
    """A successful call represents one accepted mailbox send in the pilot."""
    if not connection["refresh_ticket"].startswith("demo_"):
        raise ValueError("Only fixture tickets are supported")
    db.execute("INSERT INTO replies VALUES (?,?,?,?,?,?)",
               new_id(), message["id"], message["sender"], text, "simulated", int(time()))
