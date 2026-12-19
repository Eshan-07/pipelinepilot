from fastapi import FastAPI, Response, status
from sqlalchemy import text

from app import db

app = FastAPI(title="PipelinePilot API")


@app.get("/health")
def health(response: Response):
    try:
        with db.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "up"}
    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded", "database": "down"}
