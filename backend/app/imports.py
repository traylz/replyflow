"""Partner export handoff. The source exercise replays decoded records only."""
import json
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from .database import new_id
from .model import FIXTURES
from .outlook import Letter


class ImportChoice(BaseModel):
    catalogue: Literal["starter", "studio"]


class Template(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    label: str = Field(min_length=1, max_length=60)
    instructions: str = Field(min_length=1, max_length=2000)


def save(db, owner, template):
    db.execute("""INSERT INTO snippets VALUES (?,?,?,?)
                  ON CONFLICT(owner_id,label) DO UPDATE SET instructions=excluded.instructions""",
               new_id(), owner, template.label, template.instructions)


def catalogue(db, owner):
    return db.many("SELECT id,label,instructions FROM snippets WHERE owner_id=? ORDER BY label",
                   owner)


def import_decoded(db, owner, rows):
    if len(rows) > 40:
        raise ValueError("A pack can contain up to 40 templates")
    templates = [Template.model_validate(row) for row in rows]
    for template in templates:
        save(db, owner, template)
    return catalogue(db, owner)


def fixture_pack(name):
    data = json.loads((FIXTURES / "templates.json").read_text())
    return data[name]


def fixture_page():
    value = json.loads((FIXTURES / "resync.json").read_text())
    return [Letter.model_validate(entry) for entry in value["messages"]], value["cursor"]
