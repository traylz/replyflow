"""Application defaults shared by HTTP requests, scheduled tasks and queue consumers."""
import os
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    automatic_replies: bool = True
    conversation_context: bool = True
    record_reply_samples: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    member_import: bool = True
    max_review_days: int = Field(default=7, ge=1, le=90)


def load_settings(overrides=None):
    values = {}
    for name in Settings.model_fields:
        key = "REPLYFLOW_" + name.upper()
        if key in os.environ:
            values[name] = os.environ[key]
    values.update(overrides or {})
    return Settings.model_validate(values).model_dump()
