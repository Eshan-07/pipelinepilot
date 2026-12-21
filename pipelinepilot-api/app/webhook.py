import hashlib
import hmac
import json
import logging
import re

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from app import db
from app.config import settings
from app.github import make_client
from app.ingest import ingest_run

log = logging.getLogger("pipelinepilot")
router = APIRouter()

MAX_BODY_BYTES = 1_000_000
REPO_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")


def signature_ok(secret: str, body: bytes, header: str | None) -> bool:
    if not header or not header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header)


def repo_allowed(repo: str | None) -> bool:
    allowed = {r.strip() for r in settings.allowed_repos.split(",") if r.strip()}
    return bool(repo) and bool(REPO_RE.match(repo)) and repo in allowed


def process_failed_run(repo: str, run_id: int) -> None:
    """Runs in the background after the 202 reply. Never raises."""
    try:
        with make_client() as client, db.SessionLocal() as session:
            _, outcome = ingest_run(session, client, repo, run_id)
        log.warning("ingest %s run %s: %s", repo, run_id, outcome)
    except Exception:
        log.exception("ingest failed for %s run %s", repo, run_id)


@router.post("/webhooks/github")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str | None = Header(default=None),
    x_github_event: str | None = Header(default=None),
):
    if not settings.webhook_secret:
        raise HTTPException(status_code=503, detail="webhook secret not configured")

    body = await request.body()
    if len(body) > MAX_BODY_BYTES:
        raise HTTPException(status_code=413, detail="payload too large")
    if not signature_ok(settings.webhook_secret, body, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="invalid signature")

    if x_github_event == "ping":
        return {"result": "pong"}
    if x_github_event != "workflow_run":
        return {"result": "ignored", "event": x_github_event}

    try:
        payload = json.loads(body)
    except ValueError:
        raise HTTPException(status_code=400, detail="invalid JSON")

    run = payload.get("workflow_run") or {}
    if not (payload.get("action") == "completed" and run.get("conclusion") == "failure"):
        return {"result": "ignored", "reason": "not a failed completed run"}

    repo = (payload.get("repository") or {}).get("full_name")
    run_id = run.get("id")
    if not repo_allowed(repo) or not isinstance(run_id, int):
        return {"result": "ignored", "reason": "repo not allowed or bad run id"}

    background_tasks.add_task(process_failed_run, repo, run_id)
    return JSONResponse(
        status_code=202,
        content={
            "result": "accepted",
            "repo": repo,
            "github_run_id": run_id,
            "branch": run.get("head_branch"),
            "commit_sha": run.get("head_sha"),
        },
    )
