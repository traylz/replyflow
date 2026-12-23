"""Personal mailbox operations for the dashboard."""
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from . import imports, lifecycle, mailbox, review, rules
from .database import transaction


class Decision(BaseModel):
    action: Literal["approve", "dismiss"]


def routes(url, require_user, profile):
    api = APIRouter(prefix="/api")

    @api.get("/rules")
    def current_rules(user=Depends(require_user)):
        with transaction(url) as db:
            return rules.read(db, user["id"])

    @api.put("/rules")
    def apply_rules(settings: rules.Settings, user=Depends(require_user)):
        with transaction(url) as db:
            return rules.write(db, user["id"], settings)

    @api.get("/drafts")
    def drafts(user=Depends(require_user)):
        with transaction(url) as db:
            return review.pending(db, user["id"])

    @api.post("/drafts/{draft_id}")
    def decide(draft_id: str, choice: Decision, user=Depends(require_user)):
        with transaction(url) as db:
            state = review.decide(db, user["id"], draft_id, choice.action == "approve")
            if state is None:
                raise HTTPException(404, "Draft no longer available")
            if state == "reconnect":
                raise HTTPException(409, "Reconnect the mailbox first")
            if state == "muted":
                raise HTTPException(409, "Sender is muted")
            return {"status": state}

    @api.get("/find")
    def find(q: Annotated[str, Query(max_length=120)] = "",
             after: Annotated[str | None, Query(max_length=64)] = None,
             user=Depends(require_user)):
        with transaction(url) as db:
            page = mailbox.find(db, user["id"], q.strip(), after)
            if not page:
                raise HTTPException(400, "Invalid cursor")
            return page

    @api.get("/templates")
    def templates(user=Depends(require_user)):
        with transaction(url) as db:
            return imports.catalogue(db, user["id"])

    @api.post("/templates")
    def save(template: imports.Template, user=Depends(require_user)):
        with transaction(url) as db:
            imports.save(db, user["id"], template)
            return imports.catalogue(db, user["id"])

    @api.post("/templates/import")
    def load(selection: imports.ImportChoice, user=Depends(require_user)):
        if not profile["member_import"]:
            raise HTTPException(404, "Import unavailable")
        rows = imports.fixture_pack(selection.catalogue)
        with transaction(url) as db:
            return imports.import_decoded(db, user["id"], rows)

    @api.post("/sync")
    def sync(user=Depends(require_user)):
        with transaction(url) as db:
            count = lifecycle.resync(db, user["id"], *imports.fixture_page())
            if count is None:
                raise HTTPException(409, "Connect a mailbox first")
            return {"processed": count}

    @api.delete("/connection")
    def disconnect(user=Depends(require_user)):
        with transaction(url) as db:
            lifecycle.disconnect(db, user["id"])
        return {"connected": False}

    return api
