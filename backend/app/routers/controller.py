"""Schedules and their history."""
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app import workflows
from app.controller.cron import make_trigger
from app.controller.service import controller
from app.database import engine
from app.models.controller import WorkflowJobRun, WorkflowSchedule, with_zone

router = APIRouter(prefix="/api/controller", tags=["Schedules"])


class ScheduleIn(BaseModel):
    workflow_id: str
    workflow_name: str = ""
    cron_expr: str
    timezone: str = "UTC"
    enabled: bool = True


class ScheduleChange(BaseModel):
    enabled: Optional[bool] = None
    cron_expr: Optional[str] = None
    timezone: Optional[str] = None


def _check(cron_expr: str, zone: str) -> None:
    try:
        make_trigger(cron_expr, zone)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


def _must_exist(workflow_id: str) -> None:
    try:
        workflows.load(workflow_id)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(404, str(exc))


def _store(session: Session, sched: WorkflowSchedule) -> dict:
    session.add(sched)
    session.commit()
    controller.remove(sched.id)
    if sched.enabled:
        controller.register(sched)
    sched.next_run_at = controller.next_run(sched.id)
    session.add(sched)
    session.commit()
    session.refresh(sched)
    return with_zone(sched)


@router.get("/schedules")
def get_schedules():
    with Session(engine) as session:
        return [with_zone(s) for s in session.exec(select(WorkflowSchedule)).all()]


@router.post("/schedules")
def create_schedule(body: ScheduleIn):
    _check(body.cron_expr, body.timezone)
    _must_exist(body.workflow_id)
    with Session(engine) as session:
        return _store(session, WorkflowSchedule(**{**body.model_dump(), "workflow_name": body.workflow_name or body.workflow_id}))


@router.patch("/schedules/{schedule_id}")
def change_schedule(schedule_id: int, body: ScheduleChange):
    with Session(engine) as session:
        sched = session.get(WorkflowSchedule, schedule_id)
        if not sched:
            raise HTTPException(404, "This schedule no longer exists.")
        for field, value in body.model_dump(exclude_none=True).items():
            setattr(sched, field, value)
        _check(sched.cron_expr, sched.timezone)
        return _store(session, sched)


@router.delete("/schedules/{schedule_id}")
def delete_schedule(schedule_id: int):
    with Session(engine) as session:
        sched = session.get(WorkflowSchedule, schedule_id)
        if not sched:
            raise HTTPException(404, "This schedule no longer exists.")
        for run in session.exec(select(WorkflowJobRun).where(WorkflowJobRun.schedule_id == schedule_id)).all():
            run.schedule_id = None  # The history stays.
            session.add(run)
        session.delete(sched)
        session.commit()
        controller.remove(schedule_id)
    return {"message": "Deleted"}


@router.post("/jobs/trigger/{workflow_id}")
def run_now(workflow_id: str):
    _must_exist(workflow_id)
    return {"job_id": controller.run_now(workflow_id)}


@router.get("/queue")
def get_job_history(limit: int = 50):
    with Session(engine) as session:
        runs = session.exec(select(WorkflowJobRun).order_by(WorkflowJobRun.id.desc()).limit(max(1, min(limit, 500)))).all()
        return [with_zone(r) for r in runs]


@router.delete("/jobs/{job_id}")
def delete_job_history(job_id: int):
    with Session(engine) as session:
        job = session.get(WorkflowJobRun, job_id)
        if not job:
            raise HTTPException(404, "This run is no longer in the history.")
        session.delete(job)
        session.commit()
    return {"message": "Deleted"}
