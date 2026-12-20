import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app
from app.models import Base, WorkflowRun

client = TestClient(app)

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
def tables_and_cleanup():
    Base.metadata.create_all(db.engine)
    yield
    with db.SessionLocal() as s:
        s.query(WorkflowRun).filter(WorkflowRun.repo == "test/repo").delete()
        s.commit()


def test_create_and_fetch_run():
    r = client.post("/runs", json=VALID)
    assert r.status_code == 201
    run_id = r.json()["id"]
    g = client.get(f"/runs/{run_id}")
    assert g.status_code == 200
    assert g.json()["branch"] == "fail/example"
    assert "log_text" not in g.json()


def test_missing_run_is_404():
    assert client.get("/runs/999999999").status_code == 404


def test_bad_status_is_rejected():
    r = client.post("/runs", json={**VALID, "status": "banana"})
    assert r.status_code == 422
