from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app import db
from app.main import app

client = TestClient(app)


def test_health_ok_when_database_is_up():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "database": "up"}


def test_health_503_when_database_is_down(monkeypatch):
    dead = create_engine("postgresql+psycopg://x:y@127.0.0.1:1/z")
    monkeypatch.setattr(db, "engine", dead)
    r = client.get("/health")
    assert r.status_code == 503
    assert r.json() == {"status": "degraded", "database": "down"}
