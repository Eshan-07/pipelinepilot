"""Fetch one failed run and store it: python -m scripts.ingest_run OWNER/REPO RUN_ID"""
import sys

from app import db
from app.github import make_client
from app.ingest import ingest_run
from app.models import Base


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: python -m scripts.ingest_run OWNER/REPO RUN_ID")
        return 2
    repo, run_id = sys.argv[1], int(sys.argv[2])
    Base.metadata.create_all(db.engine)
    with make_client() as client, db.SessionLocal() as session:
        row, outcome = ingest_run(session, client, repo, run_id)
    if row is None:
        print(outcome)
    else:
        print(outcome, "-> id", row.id, "| step:", row.failed_step,
              "| log chars:", len(row.log_text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
