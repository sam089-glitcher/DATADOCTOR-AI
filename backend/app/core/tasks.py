from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
import logging
from typing import Callable
from celery import Celery
from app.core.config import settings
from app.core.database import SessionLocal
from app.models.entities import AnalysisJob

celery_app = Celery(
    "datadoctor",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery_app.conf.update(
    worker_prefetch_multiplier=1,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_time_limit=settings.processing_timeout_seconds + 30,
    task_soft_time_limit=settings.processing_timeout_seconds,
)

_local_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="datadoctor-worker")


def update_job_progress(job_id: str, progress: int, stage_message: str, attempt) -> None:
    db = SessionLocal()
    try:
        db.query(AnalysisJob).filter_by(id=job_id, status="running", started_at=attempt).update({
            "progress": max(0, min(100, int(progress))), "stage_message": stage_message[:255]})
        db.commit()
    finally:
        db.close()


def execute_job_by_id(job_id: str) -> None:
    """Executes any persisted AnalysisJob cleanly inside its own DB session."""
    from app.services.job_runner import run_persisted_job

    db = SessionLocal()
    attempt = None
    try:
        claimed = db.query(AnalysisJob).filter_by(id=job_id, status="pending").update({"status": "running"})
        if not claimed:
            return
        job = db.get(AnalysisJob, job_id)
        job.progress = 5
        job.stage_message = "Initializing analysis worker"
        attempt = job.started_at = datetime.now(timezone.utc)
        db.commit()

        result_ref_id, result_summary = run_persisted_job(db, job, lambda p, msg: update_job_progress(job_id, p, msg, attempt))

        # Fence off a lost worker. Commit its results and completion together or neither.
        current = db.query(AnalysisJob).filter_by(id=job_id,status="running",started_at=attempt).with_for_update().first()
        if not current:
            db.rollback()
            return
        # Recheck access after long computations, before committing their results.
        from app.models.tenancy import DatasetScope, Membership
        from app.services.plans import allow_job
        scope = db.get(DatasetScope, job.dataset_id, populate_existing=True)
        member = db.get(Membership, (job.user_id, scope.workspace_id, ), populate_existing=True,
                        with_for_update=True) if scope else None
        if not member or member.role == "viewer" or not allow_job(db, scope.workspace_id, job.job_type, member.role):
            raise PermissionError("Workspace access changed during processing.")
        job.status = "completed"
        job.progress = 100
        job.stage_message = "Completed"
        job.result_ref_id = result_ref_id
        job.result_json = result_summary
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        db.rollback()
        job = db.query(AnalysisJob).filter_by(id=job_id,status="running",started_at=attempt).with_for_update().first()
        if job and attempt:
            job.status = "failed"
            job.error_message = "Analysis failed. Check the dataset, model settings and class sizes."
            job.stage_message = "Failed"
            job.completed_at = datetime.now(timezone.utc)
            db.commit()
        logging.getLogger("datadoctor").error("Job failed (%s)", type(exc).__name__)
    finally:
        db.close()


@celery_app.task(name="datadoctor.execute_job")
def run_celery_job(job_id: str) -> str:
    execute_job_by_id(job_id)
    return job_id


def dispatch_background_job(job: AnalysisJob, db, run_sync: bool = False) -> AnalysisJob:
    """Dispatches a job via Celery (if configured) or local background thread pool."""
    if run_sync:
        execute_job_by_id(job.id)
        db.refresh(job)
        return job

    if settings.use_celery:
        async_res = run_celery_job.delay(job.id)
        job.celery_task_id = str(async_res.id)
        db.commit()
        db.refresh(job)
        return job

    _local_executor.submit(execute_job_by_id, job.id)
    return job

def recover_jobs():
    """Recover interrupted Celery claims after the hard runtime budget plus a safety margin."""
    if not settings.use_celery:
        return
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=settings.processing_timeout_seconds + 120)
    with SessionLocal() as db:
        rows = db.query(AnalysisJob).filter(
            ((AnalysisJob.status == "running") & (AnalysisJob.started_at < cutoff)) |
            ((AnalysisJob.status == "pending") & (AnalysisJob.created_at < cutoff) &
             (AnalysisJob.celery_task_id.is_(None)))
        ).order_by(AnalysisJob.created_at).limit(20).with_for_update(skip_locked=True).all()
        pending = []
        for job in rows:
            retries = job.config_json.get("_worker_recoveries", 0)
            if retries >= 2:
                job.status,job.completed_at = "failed",now
                job.error_message = "Worker interrupted repeatedly. Review capacity and retry manually."
                job.stage_message = "Interrupted"
                continue
            job.config_json = {**job.config_json, "_worker_recoveries": retries + 1}
            job.status, job.started_at, job.celery_task_id = "pending",None,None
            job.stage_message, job.progress = "Recovering interrupted job",0
            pending.append(job.id)
        db.commit()
        for key in pending:
            task = run_celery_job.delay(key)
            db.query(AnalysisJob).filter_by(id=key,status="pending").update({"celery_task_id":str(task.id)})
            db.commit()
