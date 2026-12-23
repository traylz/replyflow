"""Offline equivalents of the two task entrypoints and scheduled cleanup."""
import argparse
import json
import os
import sys
from pathlib import Path

from time import time
from . import consent
from .database import migrate, transaction
from .ingest import Job
from .lifecycle import sweep
from .model import Catalogue, Chat
from .queueing import consume
from .settings import load_settings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("task", choices=["api", "worker", "cleanup", "renew"])
    parser.add_argument("--job-file", type=Path)
    args = parser.parse_args()
    url = os.getenv("DATABASE_URL", "review.sqlite")
    if args.task == "api":
        import uvicorn
        uvicorn.run("app.api:app", host="127.0.0.1", port=8080)
        return
    migrate(url)
    if args.task == "renew":
        with transaction(url) as db:
            print(json.dumps(consent.renew_due(db, consent.Partner(), int(time()))))
        return
    if args.task == "cleanup":
        with transaction(url) as db:
            print(json.dumps({"removed": sweep(db)}))
        return
    batch = args.job_file.read_text() if args.job_file else sys.stdin.read()
    profile = load_settings()
    for row in json.loads(batch or "[]"):
        print(consume(url, Job(**row), profile, Chat(Catalogue())))


if __name__ == "__main__":
    main()
