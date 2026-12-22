import pytest
from fastapi.testclient import TestClient

from app import db
from app.config import settings
from app.main import app
from app.models import Base, WorkflowRun

client = TestClient(app)
AUTH = {"X-API-Key": "test-key"}

RUN = {
    "repo": "test/repo",
    "branch": "fail/example",
    "commit_sha": "abc1234",
    "workflow_name": "CI",
    "status": "failure",
    "failed_step": "Smoke test",
    "log_text": "FATAL: required environment variable DATABASE_URL is not set",
}


@pytest.fixture(autouse=True)
def setup(monkeypatch):
    monkeypatch.setattr(settings, "api_key", "test-key")
    Base.metadata.create_all(db.engine)
    yield
    with db.SessionLocal() as s:
        s.query(WorkflowRun).filter(WorkflowRun.repo == "test/repo").delete()
        s.commit()


def test_classify_stores_label_rule_and_evidence():
    run_id = client.post("/runs", json=RUN, headers=AUTH).json()["id"]
    r = client.post(f"/runs/{run_id}/classify", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["label"] == "config_error"
    assert body["label_rule"] == "env-var-not-set"
    assert "DATABASE_URL" in body["label_evidence"]
    assert client.get(f"/runs/{run_id}", headers=AUTH).json()["label"] == "config_error"


def test_classify_missing_run_is_404():
    assert client.post("/runs/999999999/classify", headers=AUTH).status_code == 404


def test_classify_needs_api_key():
    assert client.post("/runs/1/classify").status_code == 401
