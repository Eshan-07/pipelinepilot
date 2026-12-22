from datetime import datetime, timezone

from sqlalchemy import BigInteger, DateTime, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    repo: Mapped[str] = mapped_column(String(200))
    branch: Mapped[str] = mapped_column(String(200))
    commit_sha: Mapped[str] = mapped_column(String(40))
    workflow_name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(30))
    failed_step: Mapped[str | None] = mapped_column(String(200), nullable=True)
    github_run_id: Mapped[int | None] = mapped_column(
        BigInteger, unique=True, nullable=True
    )
    label: Mapped[str | None] = mapped_column(String(40), nullable=True)
    label_rule: Mapped[str | None] = mapped_column(String(60), nullable=True)
    label_evidence: Mapped[str | None] = mapped_column(String(300), nullable=True)
    log_text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
