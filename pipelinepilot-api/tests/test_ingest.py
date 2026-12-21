import httpx
import pytest

from app import db
from app.ingest import ingest_run
from app.models import Base, WorkflowRun

REPO = "test/ingest"
RUN_ID = 900000001

FAILED_JOBS = [
    {"id": 1, "conclusion": "success", "steps": []},
    {
        "id": 2,
        "conclusion": "failure",
        "steps": [
            {"name": "Set up job", "conclusion": "success"},
            {"name": "Install dependencies", "conclusion": "failure"},
        ],
    },
]


def make_client(jobs):
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == f"/repos/{REPO}/actions/runs/{RUN_ID}":
            return httpx.Response(
                200, json={"name": "CI", "head_branch": "fail/x", "head_sha": "a" * 40}
            )
        if path == f"/repos/{REPO}/actions/runs/{RUN_ID}/jobs":
            return httpx.Response(200, json={"jobs": jobs})
        if path == f"/repos/{REPO}/actions/jobs/2/logs":
            return httpx.Response(200, text="ERROR: No matching distribution found")
        return httpx.Response(404)

    return httpx.Client(
        base_url="https://api.github.com", transport=httpx.MockTransport(handler)
    )


@pytest.fixture(autouse=True)
def tables_and_cleanup():
    Base.metadata.create_all(db.engine)
    yield
    with db.SessionLocal() as s:
        s.query(WorkflowRun).filter(WorkflowRun.repo == REPO).delete()
        s.commit()


def test_stores_failed_job_and_step():
    with db.SessionLocal() as s:
        row, outcome = ingest_run(s, make_client(FAILED_JOBS), REPO, RUN_ID)
    assert outcome == "stored"
    assert row.failed_step == "Install dependencies"
    assert row.branch == "fail/x"
    assert "No matching distribution" in row.log_text


def test_same_run_is_stored_only_once():
    with db.SessionLocal() as s:
        ingest_run(s, make_client(FAILED_JOBS), REPO, RUN_ID)
        _, outcome = ingest_run(s, make_client(FAILED_JOBS), REPO, RUN_ID)
        count = s.query(WorkflowRun).filter(WorkflowRun.repo == REPO).count()
    assert outcome == "duplicate"
    assert count == 1


def test_run_without_failed_job_is_skipped():
    ok_jobs = [{"id": 1, "conclusion": "success", "steps": []}]
    with db.SessionLocal() as s:
        row, outcome = ingest_run(s, make_client(ok_jobs), REPO, RUN_ID)
    assert row is None
    assert outcome == "no_failed_job"
