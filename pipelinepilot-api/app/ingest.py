import httpx
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import WorkflowRun

MAX_LOG_CHARS = 5_000_000


def ingest_run(session: Session, client: httpx.Client, repo: str, run_id: int):
    """Fetch one failed run from GitHub and store it. Returns (row, outcome)."""
    existing = session.scalar(
        select(WorkflowRun).where(WorkflowRun.github_run_id == run_id)
    )
    if existing:
        return existing, "duplicate"

    info = client.get(f"/repos/{repo}/actions/runs/{run_id}")
    info.raise_for_status()
    info = info.json()

    jobs = client.get(
        f"/repos/{repo}/actions/runs/{run_id}/jobs", params={"per_page": 100}
    )
    jobs.raise_for_status()
    failed = next(
        (j for j in jobs.json()["jobs"] if j.get("conclusion") == "failure"), None
    )
    if failed is None:
        return None, "no_failed_job"

    step = next(
        (s["name"] for s in failed.get("steps", []) if s.get("conclusion") == "failure"),
        None,
    )
    log = client.get(f"/repos/{repo}/actions/jobs/{failed['id']}/logs")
    log.raise_for_status()

    row = WorkflowRun(
        repo=repo,
        branch=info["head_branch"],
        commit_sha=info["head_sha"],
        workflow_name=info["name"],
        status="failure",
        failed_step=step,
        github_run_id=run_id,
        log_text=log.text[-MAX_LOG_CHARS:],
    )
    session.add(row)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        existing = session.scalar(
            select(WorkflowRun).where(WorkflowRun.github_run_id == run_id)
        )
        return existing, "duplicate"
    return row, "stored"
