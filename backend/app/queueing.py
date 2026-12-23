"""Adapter for replaying a queue consumer locally, one transaction per job."""
from .database import transaction
from .worker import process


def consume(url, job, profile, model):
    with transaction(url) as db:
        return process(db, job, profile, model)
