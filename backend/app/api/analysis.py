from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, get_owned_dataset
from app.core.tasks import dispatch_background_job
from app.models.entities import AnalysisJob, AnalysisResult, FairnessResult, User
from app.schemas.analysis import (
    FairnessRequest,
    ImbalanceRequest,
    ProfileRequest,
    QualityRequest,
)
from app.services.fairness import analyze_fairness
from app.services.imbalance import analyze_imbalance
from app.services.job_runner import load_dataset_df, resolve_version
from app.services.readiness import Purpose, assess
from app.services.profiling import profile_dataset

router = APIRouter(prefix="/datasets", tags=["analysis"])


@router.get("/{dataset_id}/readiness")
def readiness(dataset_id: str, purpose: Purpose, target: str | None = None, timestamp: str | None = None,
              version_id: str | None = None, user=Depends(get_current_user), db: Session = Depends(get_db)):
    ds = get_owned_dataset(dataset_id, user, db)
    df, version = load_dataset_df(db, ds, version_id)
    return {"version_id": version.id, **assess(df, purpose, target, timestamp)}


@router.post("/{dataset_id}/profile")
def run_profile(
    dataset_id: str,
    payload: ProfileRequest = ProfileRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    version = resolve_version(db, ds, payload.version_id)

    if payload.run_async:
        job = AnalysisJob(
            user_id=current_user.id,
            dataset_id=ds.id,
            version_id=version.id,
            job_type="profile",
            config_json=payload.model_dump(),
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        job = dispatch_background_job(job, db, run_sync=False)
        return {"mode": "async", "job_id": job.id, "status": job.status}

    df, version = load_dataset_df(db, ds, version.id)
    prof = profile_dataset(df)
    if ds.active_version_id == version.id:
        ds.health_score = prof["quality_score"]
    res = AnalysisResult(
        dataset_id=ds.id,
        version_id=version.id,
        analysis_type="profile",
        config_json=payload.model_dump(),
        result_json=prof,
    )
    db.add(res)
    db.commit()
    return {"dataset_id": ds.id, "version_id": version.id, "version_label": version.label, "profile": prof}


@router.get("/{dataset_id}/profile")
def get_profile(
    dataset_id: str,
    version_id: str | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    version = resolve_version(db, ds, version_id)
    latest = (
        db.query(AnalysisResult)
        .filter(
            AnalysisResult.dataset_id == ds.id,
            AnalysisResult.version_id == version.id,
            AnalysisResult.analysis_type.in_(["profile", "quality"]),
        )
        .order_by(AnalysisResult.created_at.desc())
        .first()
    )
    if latest:
        return {"dataset_id": ds.id, "version_id": version.id, "version_label": version.label, "profile": latest.result_json}

    df, version = load_dataset_df(db, ds, version.id)
    prof = profile_dataset(df)
    return {"dataset_id": ds.id, "version_id": version.id, "version_label": version.label, "profile": prof}


@router.post("/{dataset_id}/quality-analysis")
def quality_analysis(
    dataset_id: str,
    payload: QualityRequest = QualityRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    df, version = load_dataset_df(db, ds, payload.version_id)
    prof = profile_dataset(df)
    if ds.active_version_id == version.id:
        ds.health_score = prof["quality_score"]
    res = AnalysisResult(
        dataset_id=ds.id,
        version_id=version.id,
        analysis_type="quality",
        config_json=payload.model_dump(),
        result_json=prof,
    )
    db.add(res)
    db.commit()
    return {
        "dataset_id": ds.id,
        "version_id": version.id,
        "version_label": version.label,
        "health_score": prof["quality_score"],
        "health_score_breakdown": prof["health_score_breakdown"],
        "quality": prof,
    }


@router.post("/{dataset_id}/imbalance-analysis")
def imbalance_analysis(
    dataset_id: str,
    payload: ImbalanceRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    df, version = load_dataset_df(db, ds, payload.version_id)
    if payload.target_column not in df.columns:
        raise HTTPException(422, f"Target column '{payload.target_column}' does not exist.")
    result = analyze_imbalance(
        df,
        payload.target_column,
        compare_resampling=payload.compare_resampling,
        resampling_methods=payload.resampling_methods,
    )
    ds.default_target_column = payload.target_column
    res = AnalysisResult(
        dataset_id=ds.id,
        version_id=version.id,
        analysis_type="imbalance",
        config_json=payload.model_dump(),
        result_json=result or {},
    )
    db.add(res)
    db.commit()
    return {"dataset_id": ds.id, "version_id": version.id, "imbalance": result}


@router.get("/{dataset_id}/imbalance-analysis")
def get_latest_imbalance(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    latest = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.dataset_id == ds.id, AnalysisResult.version_id == ds.active_version_id, AnalysisResult.analysis_type == "imbalance")
        .order_by(AnalysisResult.created_at.desc())
        .first()
    )
    return {"dataset_id": ds.id, "imbalance": latest.result_json if latest else None}


@router.post("/{dataset_id}/fairness-analysis")
def fairness_analysis(
    dataset_id: str,
    payload: FairnessRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    df, version = load_dataset_df(db, ds, payload.version_id)
    if payload.sensitive_column not in df.columns:
        raise HTTPException(422, f"Sensitive column '{payload.sensitive_column}' does not exist.")
    if payload.target_column and payload.target_column not in df.columns:
        raise HTTPException(422, f"Target column '{payload.target_column}' does not exist.")

    if payload.experiment_id is not None:
        raise HTTPException(422, "This audit fits a separate holdout model. Omit experiment_id.")
    result = analyze_fairness(
        df,
        target=payload.target_column,
        sensitive=payload.sensitive_column,
        positive_label=payload.positive_label,
    )
    ds.default_sensitive_column = payload.sensitive_column
    if payload.target_column:
        ds.default_target_column = payload.target_column

    fair_row = FairnessResult(
        dataset_id=ds.id,
        version_id=version.id,
        experiment_id=payload.experiment_id,
        sensitive_column=payload.sensitive_column,
        target_column=payload.target_column,
        result_json=result,
    )
    db.add(fair_row)
    db.commit()
    db.refresh(fair_row)
    return {"id": fair_row.id, "dataset_id": ds.id, "version_id": version.id, "fairness": result}


@router.get("/{dataset_id}/fairness-analysis")
def get_latest_fairness(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    latest = (
        db.query(FairnessResult)
        .filter(FairnessResult.dataset_id == ds.id, FairnessResult.version_id == ds.active_version_id)
        .order_by(FairnessResult.created_at.desc())
        .first()
    )
    return {"dataset_id": ds.id, "fairness": latest.result_json if latest else None}
