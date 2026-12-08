from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import traceback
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
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_time_limit=settings.processing_timeout_seconds + 30,
    task_soft_time_limit=settings.processing_timeout_seconds,
)

_local_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="datadoctor-worker")


def update_job_progress(job_id: str, progress: int, stage_message: str) -> None:
    db = SessionLocal()
    try:
        job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if job:
            job.progress = max(0, min(100, int(progress)))
            job.stage_message = stage_message[:255]
            db.commit()
    finally:
        db.close()


def execute_job_by_id(job_id: str) -> None:
    """Executes any persisted AnalysisJob cleanly inside its own DB session."""
    from app.services.job_runner import run_persisted_job

    db = SessionLocal()
    try:
        job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if not job:
            return
        job.status = "running"
        job.progress = 5
        job.stage_message = "Initializing analysis worker"
        job.started_at = datetime.now(timezone.utc)
        db.commit()

        result_ref_id, result_summary = run_persisted_job(db, job, lambda p, msg: update_job_progress(job_id, p, msg))

        db.refresh(job)
        job.status = "completed"
        job.progress = 100
        job.stage_message = "Completed"
        job.result_ref_id = result_ref_id
        job.result_json = result_summary
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        db.rollback()
        job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.error_message = f"{type(exc).__name__}: {str(exc)[:800]}"
            job.stage_message = "Failed"
            job.completed_at = datetime.now(timezone.utc)
            db.commit()
        traceback.print_exc()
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
