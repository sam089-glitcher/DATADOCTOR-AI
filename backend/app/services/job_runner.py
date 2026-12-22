import math
from fastapi import HTTPException
from typing import Any, Callable
from sqlalchemy.orm import Session


def _sanitize_json(obj: Any) -> Any:
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_json(v) for v in obj]
    return obj
from app.models.tenancy import DatasetScope, Membership
from app.core.storage import get_storage
from app.models.entities import (
    AnalysisJob,
    AnalysisResult,
    Dataset,
    DatasetVersion,
    FairnessResult,
    ModelExperiment,
    ModelMetrics,
)
from app.services.fairness import analyze_fairness
from app.services.imbalance import analyze_imbalance
from app.services.loader import load_dataframe_from_storage
from app.services.model_diagnostics import run_model_training_suite
from app.services.profiling import profile_dataset


def resolve_version(db: Session, dataset: Dataset, version_id: str | None = None) -> DatasetVersion:
    vid = version_id if version_id is not None else dataset.active_version_id
    version = None
    if vid:
        version = (
            db.query(DatasetVersion)
            .filter(DatasetVersion.id == vid, DatasetVersion.dataset_id == dataset.id)
            .first()
        )
    if not version and vid is not None:
        raise HTTPException(404, "Dataset version not found.")
    if not version:
        version = (
            db.query(DatasetVersion)
            .filter(DatasetVersion.dataset_id == dataset.id)
            .order_by(DatasetVersion.version_number.desc())
            .first()
        )
    if not version:
        raise ValueError("No dataset version found.")
    return version


def load_dataset_df(db: Session, dataset: Dataset, version_id: str | None = None):
    version = resolve_version(db, dataset, version_id)
    storage = get_storage()
    fmt = "csv" if not version.is_original else dataset.file_format
    df = load_dataframe_from_storage(version.storage_key, fmt, storage, dataset.encoding)
    return df, version


def run_persisted_job(
    db: Session,
    job: AnalysisJob,
    progress_cb: Callable[[int, str], None],
) -> tuple[str | None, dict[str, Any]]:
    dataset = db.query(Dataset).filter(Dataset.id == job.dataset_id).first()
    if not dataset:
        raise ValueError("Dataset no longer exists.")
    scope = db.get(DatasetScope, dataset.id)
    member = db.get(Membership, (job.user_id, scope.workspace_id)) if scope else None
    from app.services.plans import allow_job
    if not member or member.role == "viewer" or not allow_job(db, scope.workspace_id, job.job_type, member.role):
        raise PermissionError("Workspace access revoked.")
    df, version = load_dataset_df(db, dataset, job.version_id)
    cfg = job.config_json or {}

    if job.job_type in {"profile", "quality"}:
        progress_cb(30, "Computing statistical and quality indicators")
        prof = profile_dataset(df)
        if dataset.active_version_id == version.id:
            dataset.health_score = prof["quality_score"]
        res = AnalysisResult(
            dataset_id=dataset.id,
            version_id=version.id,
            analysis_type=job.job_type,
            config_json=cfg,
            result_json=prof,
        )
        db.add(res)
        db.flush()
        db.refresh(res)
        return res.id, {"health_score": prof["quality_score"], "rows": prof["rows"], "columns": prof["columns_count"]}

    if job.job_type == "imbalance":
        progress_cb(35, "Analyzing class distribution and resampling strategies")
        imb = analyze_imbalance(
            df,
            cfg.get("target_column"),
            compare_resampling=bool(cfg.get("compare_resampling", False)),
            resampling_methods=cfg.get("resampling_methods"),
        )
        res = AnalysisResult(
            dataset_id=dataset.id,
            version_id=version.id,
            analysis_type="imbalance",
            config_json=cfg,
            result_json=imb or {},
        )
        db.add(res)
        db.flush()
        db.refresh(res)
        return res.id, {"ratio": (imb or {}).get("ratio"), "severity": (imb or {}).get("severity")}

    if job.job_type == "fairness":
        progress_cb(35, "Evaluating statistical bias and Fairlearn group metrics")
        fair = analyze_fairness(
            df,
            cfg.get("target_column"),
            cfg.get("sensitive_column"),
            positive_label=cfg.get("positive_label"),
        )
        f_row = FairnessResult(
            dataset_id=dataset.id,
            version_id=version.id,
            experiment_id=cfg.get("experiment_id"),
            sensitive_column=cfg.get("sensitive_column", ""),
            target_column=cfg.get("target_column"),
            result_json=fair,
        )
        db.add(f_row)
        db.flush()
        db.refresh(f_row)
        return f_row.id, {"sensitive_column": f_row.sensitive_column, "status": fair.get("status")}

    if job.job_type in {"train_baseline", "train_models"}:
        progress_cb(12, "Preparing train, validation and test partitions")
        suite = run_model_training_suite(
            df=df,
            target_column=cfg["target_column"],
            task_type=cfg.get("task_type", "auto"),
            models=cfg.get("models") or None,
            imbalance_method=cfg.get("imbalance_method"),
            hyperparameter_tuning=bool(cfg.get("hyperparameter_tuning", False)),
            custom_hyperparams=cfg.get("hyperparameters"),
            cv_folds=int(cfg.get("cv_folds", 5)),
            test_size=float(cfg.get("test_size", 0.2)),
            val_size=float(cfg.get("val_size", 0.2)),
            random_state=int(cfg.get("random_seed", 42)),
            split_strategy=cfg.get("split_strategy", "random"),
            split_column=cfg.get("split_column"),
            progress_cb=progress_cb,
        )
        role = cfg.get("experiment_role", "baseline" if job.job_type == "train_baseline" else "optimized")
        created_ids: list[str] = []
        for item in suite["models"]:
            if item.get("status") != "completed":
                continue
            exp = ModelExperiment(
                dataset_id=dataset.id,
                version_id=version.id,
                job_id=job.id,
                experiment_role=role,
                task_type=item["task_type"],
                model_name=item["model_name"],
                target_column=item["target_column"],
                imbalance_method=item.get("imbalance_method"),
                hyperparameters_json=item.get("hyperparameters", {}),
                pipeline_steps_json=item.get("pipeline_steps", []),
                random_seed=int(cfg.get("random_seed", 42)),
                cv_folds=int(suite["split_info"]["cv_folds"]),
                split_info_json=suite["split_info"],
            )
            db.add(exp)
            db.flush()
            mm = ModelMetrics(
                experiment_id=exp.id,
                primary_metric_name=item["primary_metric_name"],
                train_score=item["train_score"],
                validation_score=item["validation_score"],
                test_score=item["test_score"],
                cv_mean=item["cv_mean"],
                cv_std=item["cv_std"],
                generalization_gap=item["generalization_gap"],
                diagnosis=item["diagnosis"],
                diagnosis_explanation=item["diagnosis_explanation"],
                train_metrics_json=item["train_metrics"],
                validation_metrics_json=item["validation_metrics"],
                test_metrics_json=item["test_metrics"],
                learning_curve_json=item.get("learning_curve"),
                confusion_matrix_json=item.get("confusion_matrix"),
                feature_importance_json=item.get("feature_importance"),
                recommendations_json=item.get("recommendations", []),
            )
            db.add(mm)
            created_ids.append(exp.id)

        if not created_ids:
            raise ValueError("No models could be evaluated.")
        diag_summary = {
            "task_type": suite["task_type"],
            "target_column": suite["target_column"],
            "best_model_name": suite["best_model_name"],
            "experiment_ids": created_ids,
            "models_summary": [
                {
                    "model_name": m.get("model_name"),
                    "status": m.get("status"),
                    "validation_score": m.get("validation_score"),
                    "diagnosis": m.get("diagnosis"),
                    "error": m.get("error"),
                }
                for m in suite["models"]
            ],
        }
        diag_res = AnalysisResult(
            dataset_id=dataset.id,
            version_id=version.id,
            analysis_type="diagnostics",
            config_json=cfg,
            result_json=_sanitize_json({**suite, "experiment_ids": created_ids}),
        )
        db.add(diag_res)
        db.flush()
        db.refresh(diag_res)
        return (created_ids[0] if created_ids else diag_res.id), diag_summary

    raise ValueError(f"Unsupported job type: {job.job_type}")
