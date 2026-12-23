"""Per-owner delivery preferences and reply style."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from .outlook import ADDRESS
from typing import Annotated


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    delivery: Literal["auto", "review"] = "auto"
    signoff: str = Field(default="", max_length=120)
    keep_days: int = Field(default=30, ge=7, le=90)
    muted: list[Annotated[str, Field(pattern=ADDRESS)]] = Field(default_factory=list, max_length=32)


def read(db, owner):
    saved = db.one("SELECT delivery,signoff,keep_days FROM rules WHERE owner_id=?", owner)
    muted = db.many("SELECT sender FROM muted_senders WHERE owner_id=? ORDER BY sender", owner)
    return Settings(**(saved or {}), muted=[m["sender"] for m in muted])


def write(db, owner, rules):
    db.execute("""INSERT INTO rules(owner_id,delivery,signoff,keep_days) VALUES (?,?,?,?)
                  ON CONFLICT(owner_id) DO UPDATE SET delivery=excluded.delivery,
                  signoff=excluded.signoff, keep_days=excluded.keep_days""",
               owner, rules.delivery, rules.signoff, rules.keep_days)
    db.execute("DELETE FROM muted_senders WHERE owner_id=?", owner)
    for address in sorted({s.lower() for s in rules.muted}):
        db.execute("INSERT INTO muted_senders VALUES (?,?)", owner, address)
    return read(db, owner)


def finish(text, rules):
    if not text:
        return ""
    if rules.signoff:
        return text[:4000-len(rules.signoff)-2] + "\n\n" + rules.signoff
    return text[:4000]
