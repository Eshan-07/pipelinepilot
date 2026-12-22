import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Response, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import db
from app.classifier import classify
from app.models import Base, WorkflowRun
from app.schemas import RunCreate, RunOut
from app.security import require_api_key
from app.webhook import router as webhook_router

log = logging.getLogger("pipelinepilot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        Base.metadata.create_all(db.engine)
    except Exception:
        log.warning("could not create tables at startup (is the database up?)")
    yield


app = FastAPI(title="PipelinePilot API", lifespan=lifespan)
app.include_router(webhook_router)


def get_session():
    with db.SessionLocal() as session:
        yield session


@app.get("/health")
def health(response: Response):
    try:
        with db.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "up"}
    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded", "database": "down"}


@app.post("/runs", response_model=RunOut, status_code=status.HTTP_201_CREATED,
          dependencies=[Depends(require_api_key)])
def create_run(payload: RunCreate, session: Session = Depends(get_session)):
    run = WorkflowRun(**payload.model_dump())
    session.add(run)
    session.commit()
    return run


@app.get("/runs/{run_id}", response_model=RunOut,
         dependencies=[Depends(require_api_key)])
def get_run(run_id: int, session: Session = Depends(get_session)):
    run = session.get(WorkflowRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return run


@app.post("/runs/{run_id}/classify", response_model=RunOut,
          dependencies=[Depends(require_api_key)])
def classify_run(run_id: int, session: Session = Depends(get_session)):
    run = session.get(WorkflowRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    result = classify(run.log_text)
    run.label = result.label
    run.label_rule = result.rule
    run.label_evidence = result.evidence
    session.commit()
    return run
