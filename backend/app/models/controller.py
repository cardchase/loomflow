from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    """UTC without a zone, which is how SQLite stores it."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def with_zone(row: SQLModel) -> Dict[str, Any]:
    """Times go out marked as UTC, so the browser can show them in local time."""
    return {k: v.replace(tzinfo=timezone.utc) if isinstance(v, datetime) else v for k, v in row.model_dump().items()}


class WorkflowSchedule(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    workflow_id: str
    workflow_name: str
    cron_expr: str  # Standard cron: "0 9 * * 1-5" is 09:00 from Monday to Friday.
    timezone: str = "UTC"
    enabled: bool = True
    created_at: datetime = Field(default_factory=utc_now, sa_type=DateTime)
    last_run_at: Optional[datetime] = Field(default=None, sa_type=DateTime)
    next_run_at: Optional[datetime] = Field(default=None, sa_type=DateTime)


class WorkflowJobRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    schedule_id: Optional[int] = Field(default=None, foreign_key="workflowschedule.id")
    workflow_id: str
    status: str = "Queued"  # Queued, Running, Success, Failed, Cancelled
    started_at: Optional[datetime] = Field(default=None, sa_type=DateTime)
    finished_at: Optional[datetime] = Field(default=None, sa_type=DateTime)
    duration_ms: Optional[int] = None
    log_output: Optional[str] = None
