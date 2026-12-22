from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, get_owned_dataset
from app.core.tasks import dispatch_background_job
from app.models.entities import AnalysisJob, AnalysisResult, ModelExperiment, ModelMetrics, User
from app.schemas.models import TrainBaselineRequest, TrainModelsRequest
from app.services.job_runner import resolve_version

router = APIRouter(tags=["diagnostics_and_models"])


def _serialize_experiment(exp: ModelExperiment, metrics: ModelMetrics | None) -> dict:
    return {
        "id": exp.id,
        "dataset_id": exp.dataset_id,
        "version_id": exp.version_id,
        "job_id": exp.job_id,
        "experiment_role": exp.experiment_role,
        "task_type": exp.task_type,
        "model_name": exp.model_name,
        "target_column": exp.target_column,
        "imbalance_method": exp.imbalance_method,
        "hyperparameters": exp.hyperparameters_json,
        "pipeline_steps": exp.pipeline_steps_json,
        "random_seed": exp.random_seed,
        "cv_folds": exp.cv_folds,
        "split_info": exp.split_info_json,
        "created_at": exp.created_at,
        "primary_metric_name": metrics.primary_metric_name if metrics else None,
        "train_score": metrics.train_score if metrics else None,
        "validation_score": metrics.validation_score if metrics else None,
        "test_score": metrics.test_score if metrics else None,
        "cv_mean": metrics.cv_mean if metrics else None,
        "cv_std": metrics.cv_std if metrics else None,
        "generalization_gap": metrics.generalization_gap if metrics else None,
        "diagnosis": metrics.diagnosis if metrics else None,
        "diagnosis_explanation": metrics.diagnosis_explanation if metrics else None,
        "train_metrics": metrics.train_metrics_json if metrics else {},
        "validation_metrics": metrics.validation_metrics_json if metrics else {},
        "test_metrics": metrics.test_metrics_json if metrics else {},
        "learning_curve": metrics.learning_curve_json if metrics else [],
        "confusion_matrix": metrics.confusion_matrix_json if metrics else None,
        "feature_importance": metrics.feature_importance_json if metrics else [],
        "recommendations": metrics.recommendations_json if metrics else [],
    }


@router.post("/datasets/{dataset_id}/train-baseline")
def train_baseline(
    dataset_id: str,
    payload: TrainBaselineRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    version = resolve_version(db, ds, payload.version_id)
    col_names = {c["name"] for c in (version.schema_json or [])}
    if payload.split_strategy != "random" and payload.split_column not in col_names:
        raise HTTPException(422, "Choose an available partition column.")
    if col_names and payload.target_column not in col_names:
        raise HTTPException(422, f"Target column '{payload.target_column}' does not exist.")
    ds.default_target_column = payload.target_column
    ds.default_task_type = payload.task_type

    cfg = payload.model_dump()
    cfg["experiment_role"] = "baseline"
    job = AnalysisJob(
        user_id=current_user.id,
        dataset_id=ds.id,
        version_id=version.id,
        job_type="train_baseline",
        config_json=cfg,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    job = dispatch_background_job(job, db, run_sync=not payload.run_async)
    return {
        "job_id": job.id,
        "status": job.status,
        "progress": job.progress,
        "stage_message": job.stage_message,
        "result_json": job.result_json,
        "error_message": job.error_message,
    }


@router.get("/datasets/{dataset_id}/diagnostics")
def get_diagnostics(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    latest = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.dataset_id == ds.id, AnalysisResult.version_id == ds.active_version_id, AnalysisResult.analysis_type == "diagnostics")
        .order_by(AnalysisResult.created_at.desc())
        .first()
    )
    exps = (
        db.query(ModelExperiment)
        .filter(ModelExperiment.dataset_id == ds.id)
        .order_by(ModelExperiment.created_at.desc())
        .all()
    )
    serialized = [_serialize_experiment(e, e.metrics) for e in exps]
    return {
        "dataset_id": ds.id,
        "latest_diagnostics": latest.result_json if latest else None,
        "experiments": serialized,
    }


@router.post("/datasets/{dataset_id}/models/train")
def train_models(
    dataset_id: str,
    payload: TrainModelsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    version = resolve_version(db, ds, payload.version_id)
    version_cols = {c["name"] for c in (version.schema_json or [])}
    if payload.split_strategy != "random" and payload.split_column not in version_cols:
        raise HTTPException(422, "Choose an available partition column.")
    if version_cols and payload.target_column not in version_cols:
        raise HTTPException(422, f"Target column '{payload.target_column}' does not exist in selected dataset version.")

    ds.default_target_column = payload.target_column
    ds.default_task_type = payload.task_type

    job = AnalysisJob(
        user_id=current_user.id,
        dataset_id=ds.id,
        version_id=version.id,
        job_type="train_models",
        config_json=payload.model_dump(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    job = dispatch_background_job(job, db, run_sync=not payload.run_async)
    return {
        "job_id": job.id,
        "status": job.status,
        "progress": job.progress,
        "stage_message": job.stage_message,
        "result_json": job.result_json,
        "error_message": job.error_message,
    }


@router.get("/datasets/{dataset_id}/models")
def list_models(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    exps = (
        db.query(ModelExperiment)
        .filter(ModelExperiment.dataset_id == ds.id)
        .order_by(ModelExperiment.created_at.desc())
        .all()
    )
    return [_serialize_experiment(e, e.metrics) for e in exps]


@router.get("/models/{model_id}/metrics")
def get_model_metrics(
    model_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exp = db.query(ModelExperiment).filter(ModelExperiment.id == model_id).first()
    if not exp:
        raise HTTPException(404, "Model experiment not found.")
    get_owned_dataset(exp.dataset_id, current_user, db)
    return _serialize_experiment(exp, exp.metrics)
