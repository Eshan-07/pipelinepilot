import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from app import webhook
from app.config import settings
from app.main import app

client = TestClient(app)
SECRET = "test-secret"
REPO = "Eshan-07/pipelinepilot"


def failed_payload(repo=REPO):
    return {
        "action": "completed",
        "repository": {"full_name": repo},
        "workflow_run": {
            "id": 1,
            "conclusion": "failure",
            "head_branch": "fail/x",
            "head_sha": "abc1234",
        },
    }


@pytest.fixture(autouse=True)
def setup(monkeypatch):
    monkeypatch.setattr(settings, "webhook_secret", SECRET)
    monkeypatch.setattr(settings, "allowed_repos", REPO)
    calls = []
    monkeypatch.setattr(webhook, "process_failed_run", lambda repo, run_id: calls.append((repo, run_id)))
    return calls


def sign(body: bytes) -> str:
    return "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()


def send(payload, event="workflow_run", signature="auto"):
    body = json.dumps(payload).encode()
    headers = {"X-GitHub-Event": event, "Content-Type": "application/json"}
    if signature == "auto":
        headers["X-Hub-Signature-256"] = sign(body)
    elif signature is not None:
        headers["X-Hub-Signature-256"] = signature
    return client.post("/webhooks/github", content=body, headers=headers)


def test_ping_with_valid_signature():
    r = send({"zen": "hi"}, event="ping")
    assert r.status_code == 200
    assert r.json() == {"result": "pong"}


def test_bad_signature_is_rejected():
    assert send(failed_payload(), signature="sha256=" + "0" * 64).status_code == 401


def test_missing_signature_is_rejected():
    assert send(failed_payload(), signature=None).status_code == 401


def test_failed_run_is_accepted_and_queued(setup):
    r = send(failed_payload())
    assert r.status_code == 202
    assert r.json()["branch"] == "fail/x"
    assert setup == [(REPO, 1)]


def test_successful_run_is_ignored(setup):
    ok = {"action": "completed", "repository": {"full_name": REPO},
          "workflow_run": {"id": 2, "conclusion": "success"}}
    r = send(ok)
    assert r.status_code == 200
    assert r.json()["result"] == "ignored"
    assert setup == []


def test_repo_not_on_allow_list_is_ignored(setup):
    r = send(failed_payload(repo="someone/else"))
    assert r.status_code == 200
    assert r.json()["result"] == "ignored"
    assert setup == []


def test_odd_repo_name_is_ignored(setup):
    r = send(failed_payload(repo="../../etc/passwd"))
    assert r.json()["result"] == "ignored"
    assert setup == []


def test_503_when_secret_not_configured(monkeypatch):
    monkeypatch.setattr(settings, "webhook_secret", "")
    assert send(failed_payload()).status_code == 503
