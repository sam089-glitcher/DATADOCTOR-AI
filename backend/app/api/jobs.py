import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, get_db
from app.core.security import get_current_user
from app.models.entities import AnalysisJob, User
from app.schemas.analysis import JobOut, JobStatusOut

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobOut])
def list_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(AnalysisJob)
        .filter(AnalysisJob.user_id == current_user.id)
        .order_by(AnalysisJob.created_at.desc())
        .limit(50)
        .all()
    )
    return rows


@router.get("/{job_id}", response_model=JobOut)
def get_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.user_id == current_user.id).first()
    if not job:
        raise HTTPException(404, "Job not found.")
    return job


@router.get("/{job_id}/status", response_model=JobStatusOut)
def get_job_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.user_id == current_user.id).first()
    if not job:
        raise HTTPException(404, "Job not found.")
    return JobStatusOut(
        id=job.id,
        job_type=job.job_type,
        status=job.status,
        progress=job.progress,
        stage_message=job.stage_message,
        result_ref_id=job.result_ref_id,
        error_message=job.error_message,
    )


@router.get("/{job_id}/events")
async def stream_job_events(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.user_id == current_user.id).first()
    if not job:
        raise HTTPException(404, "Job not found.")

    async def event_generator():
        for _ in range(180):
            s = SessionLocal()
            try:
                cur = s.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.user_id == current_user.id).first()
                if not cur:
                    break
                payload = {
                    "id": cur.id,
                    "status": cur.status,
                    "progress": cur.progress,
                    "stage_message": cur.stage_message,
                    "result_ref_id": cur.result_ref_id,
                    "error_message": cur.error_message,
                }
                yield f"data: {json.dumps(payload)}\n\n"
                if cur.status in {"completed", "failed"}:
                    break
            finally:
                s.close()
            await asyncio.sleep(0.7)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
