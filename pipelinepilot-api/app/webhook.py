import hashlib
import hmac
import json

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from app.config import settings

router = APIRouter()

MAX_BODY_BYTES = 1_000_000


def signature_ok(secret: str, body: bytes, header: str | None) -> bool:
    if not header or not header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header)


@router.post("/webhooks/github")
async def github_webhook(
    request: Request,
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
    if payload.get("action") == "completed" and run.get("conclusion") == "failure":
        return JSONResponse(
            status_code=202,
            content={
                "result": "accepted",
                "github_run_id": run.get("id"),
                "branch": run.get("head_branch"),
                "commit_sha": run.get("head_sha"),
            },
        )
    return {"result": "ignored", "reason": "not a failed completed run"}
