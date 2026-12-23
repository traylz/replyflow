from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path
from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from . import accounts, assistant, consent, conversations, dashboard, ingest, mailbox, outlook, queueing, rules
from .model import Catalogue, Chat
from .database import migrate, transaction
from .settings import load_settings

ROOT = Path(__file__).resolve().parents[2]
BEARER = HTTPBearer()


class Credentials(BaseModel):
    address: str = Field(pattern=outlook.ADDRESS)
    password: str = Field(min_length=12, max_length=128)


class ConsentReturn(BaseModel):
    state: str = Field(min_length=16, max_length=256)


class Preferences(BaseModel):
    enabled: bool
    instructions: str = Field(max_length=2000)


class Preview(BaseModel):
    subject: str = Field(max_length=250)
    body: str = Field(min_length=1, max_length=16000)


def create_app(url=None, model=None, profile=None):
    url = url or os.getenv("DATABASE_URL", "review.sqlite")
    model = model or Chat(Catalogue())
    config = load_settings(profile)

    @asynccontextmanager
    async def lifespan(app):
        migrate(url)
        logging.getLogger("replyflow").setLevel(config["log_level"])
        yield

    app = FastAPI(title="ReplyFlow", lifespan=lifespan)

    def require_user(auth: Annotated[HTTPAuthorizationCredentials, Depends(BEARER)]):
        with transaction(url) as db:
            user = accounts.current(db, auth.credentials)
        if not user:
            raise HTTPException(401, "Session expired")
        return user

    @app.post("/api/register", status_code=201)
    def register(form: Credentials):
        with transaction(url) as db:
            owner = accounts.register(db, form.address.lower(), form.password)
            if not owner:
                raise HTTPException(409, "Address already registered")
            return {"token": accounts.session(db, owner)}

    @app.post("/api/login")
    def login(form: Credentials):
        with transaction(url) as db:
            owner = accounts.authenticate(db, form.address.lower(), form.password)
            if not owner:
                raise HTTPException(401, "Invalid credentials")
            return {"token": accounts.session(db, owner)}

    @app.post("/api/logout", status_code=204)
    def logout(auth: Annotated[HTTPAuthorizationCredentials, Depends(BEARER)]):
        with transaction(url) as db:
            accounts.revoke(db, auth.credentials)
        return Response(status_code=204)

    @app.get("/api/me")
    def me(user=Depends(require_user)):
        with transaction(url) as db:
            return {"address": user["address"], **mailbox.settings(db, user["id"])}

    @app.post("/api/connect")
    def connect(user=Depends(require_user)):
        with transaction(url) as db:
            return {"state": consent.start(db, user["id"])}

    @app.post("/api/consent")
    def complete(form: ConsentReturn, user=Depends(require_user)):
        with transaction(url) as db:
            accepted = consent.finish(db, user, form.state, consent.Partner())
        if not accepted:
            raise HTTPException(409, "Start a new connection request")
        return {"connected": True}

    @app.put("/api/preferences")
    def update(form: Preferences, user=Depends(require_user)):
        with transaction(url) as db:
            mailbox.save_settings(db, user["id"], form.instructions, form.enabled)
        return {"saved": True}

    @app.get("/api/messages")
    def history(user=Depends(require_user)):
        with transaction(url) as db:
            return mailbox.history(db, user["id"])

    @app.get("/api/messages/{message_id}")
    def message(message_id: str, user=Depends(require_user)):
        with transaction(url) as db:
            item = mailbox.detail(db, user["id"], message_id)
            if not item:
                raise HTTPException(404, "Message not found")
            return item

    @app.post("/api/messages/{message_id}/summary")
    def summary(message_id: str, user=Depends(require_user)):
        with transaction(url) as db:
            result = conversations.summarise(db, user["id"], message_id, model)
        if result is None:
            raise HTTPException(404, "Message not found")
        return result

    @app.post("/api/preview")
    def preview(form: Preview, user=Depends(require_user)):
        with transaction(url) as db:
            conn = db.one("SELECT id FROM connections WHERE owner_id=?", user["id"])
            if not conn:
                raise HTTPException(409, "Connect your mailbox first")
            synthetic = dict(form.model_dump(), connection_id=conn["id"],
                             sender=user["address"], thread_key="preview")
            prefs = mailbox.settings(db, user["id"])
            text = assistant.draft(db, synthetic, prefs["instructions"], model)
            return {"text": rules.finish(text, rules.read(db, user["id"]))}

    @app.post("/events/inbox", status_code=202)
    def receive(event: outlook.Delivery, tasks: BackgroundTasks):
        with transaction(url) as db:
            job = ingest.accept(db, event)
        if job:
            tasks.add_task(queueing.consume, url, job, config, model)
        return {"received": True}

    app.include_router(dashboard.routes(url, require_user, config))
    bundle = ROOT / "frontend/dist"
    if bundle.is_dir():
        app.mount("/", StaticFiles(directory=bundle, html=True), name="web")
    return app


app = create_app()
