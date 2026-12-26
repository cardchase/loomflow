"""Runs saved workflows on a schedule."""
import logging
import time
from datetime import datetime, timezone
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler
from sqlmodel import Session, select

from app.controller.cron import make_trigger
from app.database import engine, init_db
from app.models.controller import WorkflowJobRun, WorkflowSchedule, utc_now
from app.services.executor import run_pipeline_by_id

logger = logging.getLogger("loomflow")


class VibeController:
    def __init__(self) -> None:
        self.scheduler: Optional[BackgroundScheduler] = None

    def start(self) -> None:
        init_db()
        # A run that is late by up to an hour (a sleeping laptop) still happens, once.
        self.scheduler = BackgroundScheduler(timezone="UTC", job_defaults={"coalesce": True, "max_instances": 1, "misfire_grace_time": 3600})
        with Session(engine) as session:
            for run in session.exec(select(WorkflowJobRun).where(WorkflowJobRun.status.in_(["Running", "Queued"]))).all():
                run.status, run.finished_at, run.log_output = "Failed", utc_now(), "Interrupted: Loomflow was closed during this run."
                session.add(run)
            for sched in session.exec(select(WorkflowSchedule).where(WorkflowSchedule.enabled)).all():
                try:
                    self.register(sched)
                except ValueError as exc:
                    logger.warning("The schedule for %s was skipped: %s", sched.workflow_name, exc)
            session.commit()
        self.scheduler.start()
        with Session(engine) as session:
            for sched in session.exec(select(WorkflowSchedule)).all():
                sched.next_run_at = self.next_run(sched.id)
                session.add(sched)
            session.commit()

    def shutdown(self) -> None:
        if self.scheduler and self.scheduler.running:
            self.scheduler.shutdown(wait=False)

    def register(self, sched: WorkflowSchedule) -> None:
        self.scheduler.add_job(self.dispatch, make_trigger(sched.cron_expr, sched.timezone), args=[sched.id, sched.workflow_id],
                               id=f"sched_{sched.id}", replace_existing=True)

    def remove(self, schedule_id: int) -> None:
        if self.scheduler.get_job(f"sched_{schedule_id}"):
            self.scheduler.remove_job(f"sched_{schedule_id}")

    def next_run(self, schedule_id: Optional[int]) -> Optional[datetime]:
        job = self.scheduler.get_job(f"sched_{schedule_id}")
        when = getattr(job, "next_run_time", None)
        return when.astimezone(timezone.utc).replace(tzinfo=None) if when else None

    def run_now(self, workflow_id: str) -> int:
        run_id = self._begin(None, workflow_id)
        self.scheduler.add_job(self._work, args=[run_id, workflow_id], misfire_grace_time=None)
        return run_id

    def dispatch(self, schedule_id: Optional[int], workflow_id: str) -> None:
        self._work(self._begin(schedule_id, workflow_id), workflow_id)
        with Session(engine) as session:
            sched = session.get(WorkflowSchedule, schedule_id)
            if sched:
                sched.last_run_at, sched.next_run_at = utc_now(), self.next_run(schedule_id)
                session.add(sched)
                session.commit()

    def _begin(self, schedule_id: Optional[int], workflow_id: str) -> int:
        with Session(engine) as session:
            run = WorkflowJobRun(schedule_id=schedule_id, workflow_id=workflow_id, status="Running", started_at=utc_now())
            session.add(run)
            session.commit()
            return run.id

    def _work(self, run_id: int, workflow_id: str) -> None:
        started = time.time()
        try:
            result = run_pipeline_by_id(workflow_id)
            status = {"success": "Success", "cancelled": "Cancelled"}.get(result["status"], "Failed")
            log = "\n".join(result.get("global_logs") or []) or result.get("error") or ""
        except Exception as exc:
            status, log = "Failed", str(exc)
        with Session(engine) as session:
            run = session.get(WorkflowJobRun, run_id)
            if run:  # It may have been deleted from the history while it ran.
                run.status, run.log_output, run.finished_at = status, log, utc_now()
                run.duration_ms = int((time.time() - started) * 1000)
                session.add(run)
                session.commit()


controller = VibeController()
