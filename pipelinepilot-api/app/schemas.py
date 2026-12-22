from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RunCreate(BaseModel):
    repo: str = Field(min_length=1, max_length=200)
    branch: str = Field(min_length=1, max_length=200)
    commit_sha: str = Field(min_length=7, max_length=40)
    workflow_name: str = Field(min_length=1, max_length=200)
    status: str = Field(pattern="^(failure|success|cancelled)$")
    failed_step: str | None = Field(default=None, max_length=200)
    log_text: str = Field(max_length=5_000_000)


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repo: str
    branch: str
    commit_sha: str
    workflow_name: str
    status: str
    failed_step: str | None
    label: str | None = None
    label_rule: str | None = None
    label_evidence: str | None = None
    created_at: datetime
