"""Offline equivalents of the two task entrypoints and scheduled cleanup."""
import argparse
import json
import os
from pathlib import Path

from .database import migrate, transaction
from .ingest import Job
from .lifecycle import sweep
from .model import Chat, Tape
from .queueing import consume
from .settings import load_settings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("task", choices=["api", "worker", "cleanup"])
    parser.add_argument("--job-file", type=Path)
    args = parser.parse_args()
    url = os.getenv("DATABASE_URL", "review.sqlite")
    if args.task == "api":
        import uvicorn
        uvicorn.run("app.api:app", host="127.0.0.1", port=8080)
        return
    migrate(url)
    if args.task == "cleanup":
        with transaction(url) as db:
            print(json.dumps({"removed": sweep(db)}))
        return
    if not args.job_file:
        parser.error("offline worker expects --job-file with a JSON array of recorded jobs")
    profile = load_settings()
    for row in json.loads(args.job_file.read_text()):
        print(consume(url, Job(**row), profile, Chat(Tape())))


if __name__ == "__main__":
    main()
