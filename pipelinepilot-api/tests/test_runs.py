import pytest
from fastapi.testclient import TestClient

from app import db
from app.config import settings
from app.main import app
from app.models import Base, WorkflowRun

client = TestClient(app)
KEY = "test-key"
AUTH = {"X-API-Key": KEY}

VALID = {
    "repo": "test/repo",
    "branch": "fail/example",
    "commit_sha": "abc1234",
    "workflow_name": "CI",
    "status": "failure",
    "failed_step": "Install dependencies",
    "log_text": "ERROR: No matching distribution found",
}


@pytest.fixture(autouse=True)
def tables_and_cleanup(monkeypatch):
    monkeypatch.setattr(settings, "api_key", KEY)
    Base.metadata.create_all(db.engine)
    yield
    with db.SessionLocal() as s:
        s.query(WorkflowRun).filter(WorkflowRun.repo == "test/repo").delete()
        s.commit()


def test_create_and_fetch_run():
    r = client.post("/runs", json=VALID, headers=AUTH)
    assert r.status_code == 201
    run_id = r.json()["id"]
    g = client.get(f"/runs/{run_id}", headers=AUTH)
    assert g.status_code == 200
    assert g.json()["branch"] == "fail/example"
    assert "log_text" not in g.json()


def test_missing_run_is_404():
    assert client.get("/runs/999999999", headers=AUTH).status_code == 404


def test_bad_status_is_rejected():
    r = client.post("/runs", json={**VALID, "status": "banana"}, headers=AUTH)
    assert r.status_code == 422


def test_no_key_is_rejected():
    assert client.post("/runs", json=VALID).status_code == 401
    assert client.get("/runs/1").status_code == 401


def test_wrong_key_is_rejected():
    bad = {"X-API-Key": "nope"}
    assert client.post("/runs", json=VALID, headers=bad).status_code == 401


def test_503_when_key_not_configured(monkeypatch):
    monkeypatch.setattr(settings, "api_key", "")
    assert client.post("/runs", json=VALID, headers=AUTH).status_code == 503
