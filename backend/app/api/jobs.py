import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, get_db
from app.core.security import get_current_user
from app.models.entities import AnalysisJob, User, utcnow
from app.models.tenancy import DatasetScope, Membership, LoginSession
from app.schemas.analysis import JobOut, JobStatusOut

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobOut])
def list_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(AnalysisJob).join(DatasetScope, DatasetScope.dataset_id == AnalysisJob.dataset_id)
        .filter(DatasetScope.workspace_id == current_user.workspace_id)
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
    job = db.query(AnalysisJob).join(DatasetScope, DatasetScope.dataset_id == AnalysisJob.dataset_id).filter(AnalysisJob.id == job_id, DatasetScope.workspace_id == current_user.workspace_id).first()
    if not job:
        raise HTTPException(404, "Job not found.")
    return job


@router.get("/{job_id}/status", response_model=JobStatusOut)
def get_job_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(AnalysisJob).join(DatasetScope, DatasetScope.dataset_id == AnalysisJob.dataset_id).filter(AnalysisJob.id == job_id, DatasetScope.workspace_id == current_user.workspace_id).first()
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
    job = db.query(AnalysisJob).join(DatasetScope, DatasetScope.dataset_id == AnalysisJob.dataset_id).filter(AnalysisJob.id == job_id, DatasetScope.workspace_id == current_user.workspace_id).first()
    if not job:
        raise HTTPException(404, "Job not found.")

    async def event_generator():
        for _ in range(180):
            s = SessionLocal()
            try:
                if not s.get(Membership, (current_user.id, current_user.workspace_id)) or not s.query(LoginSession).filter(LoginSession.id == current_user.session_id, LoginSession.expires_at > utcnow()).first():
                    break
                cur = s.query(AnalysisJob).join(DatasetScope, DatasetScope.dataset_id == AnalysisJob.dataset_id).filter(AnalysisJob.id == job_id, DatasetScope.workspace_id == current_user.workspace_id).first()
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
                if cur.status in {"completed", "failed", "cancelled"}:
                    break
            finally:
                s.close()
            await asyncio.sleep(0.7)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/{job_id}/cancel")
def cancel(job_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    from app.api.workspaces import audit
    ids = db.query(DatasetScope.dataset_id).filter_by(workspace_id=current_user.workspace_id)
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.dataset_id.in_(ids)).first()
    if not job:
        raise HTTPException(404, "Job not found.")
    if current_user.role == "viewer" or (job.user_id != current_user.id and current_user.role not in {"owner", "administrator"}):
        raise HTTPException(403, "Only the submitter or an administrator can cancel this job.")
    changed = db.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.status.in_(["pending", "running"])).update(
        {"status":"cancelled", "completed_at":utcnow(), "stage_message":"Cancelled by workspace member"},
        synchronize_session=False)
    if changed != 1:
        raise HTTPException(409, "This job already finished. Refresh activity.")
    audit(db, current_user, "Analysis cancelled", job_id)
    db.commit()
    return {"status": "cancelled"}
