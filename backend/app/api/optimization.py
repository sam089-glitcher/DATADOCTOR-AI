from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, get_owned_dataset
from app.core.storage import get_storage
from app.models.entities import (
    AnalysisResult,
    DatasetVersion,
    FairnessResult,
    ModelExperiment,
    OptimizationRun,
    TransformationRecord,
    User,
)
from app.schemas.optimization import OptimizationConfigRequest, OptimizationRollbackRequest
from app.services.comparison import build_before_after_comparison
from app.services.job_runner import load_dataset_df, resolve_version
from app.services.loader import infer_schema, save_version_dataframe
from app.services.optimization import execute_optimization_pipeline, recommend_optimization_steps
from app.services.profiling import profile_dataset

router = APIRouter(prefix="/datasets", tags=["optimization_and_comparison"])


@router.get("/{dataset_id}/optimization/recommendations")
def get_optimization_recommendations(
    dataset_id: str,
    version_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    df, version = load_dataset_df(db, ds, version_id)
    steps = recommend_optimization_steps(df, ds.default_target_column)
    return {
        "dataset_id": ds.id,
        "version_id": version.id,
        "target_column": ds.default_target_column,
        "recommended_steps": steps,
    }


@router.post("/{dataset_id}/optimization/preview")
def preview_optimization(
    dataset_id: str,
    payload: OptimizationConfigRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    df, version = load_dataset_df(db, ds, payload.version_id)
    target = payload.target_column if payload.target_column is not None else ds.default_target_column
    steps = [s.model_dump() for s in payload.steps]
    result = execute_optimization_pipeline(
        df=df,
        steps=steps,
        target_column=target,
        task_type=payload.task_type or ds.default_task_type,
        accept_recommended=payload.accept_recommended,
    )
    transformed_df = result["transformed_df"]
    return {
        "dataset_id": ds.id,
        "source_version_id": version.id,
        "before_summary": result["before_summary"],
        "after_summary": result["after_summary"],
        "transformations": result["transformations"],
        "pipeline_summary": result["pipeline_summary"],
        "warnings": result["warnings"],
        "preview_columns": [str(c) for c in transformed_df.columns],
        "preview_rows": transformed_df.head(10).where(transformed_df.notna(), None).to_dict(orient="records"),
    }


@router.post("/{dataset_id}/optimization/apply")
def apply_optimization(
    dataset_id: str,
    payload: OptimizationConfigRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    df, source_version = load_dataset_df(db, ds, payload.version_id)
    target = payload.target_column if payload.target_column is not None else ds.default_target_column
    steps = [s.model_dump() for s in payload.steps]
    if not steps and not payload.accept_recommended:
        raise HTTPException(422, "Provide at least one transformation step or enable accept_recommended.")

    result = execute_optimization_pipeline(
        df=df,
        steps=steps,
        target_column=target,
        task_type=payload.task_type or ds.default_task_type,
        accept_recommended=payload.accept_recommended,
    )
    transformed_df = result["transformed_df"]

    max_v = (
        db.query(DatasetVersion.version_number)
        .filter(DatasetVersion.dataset_id == ds.id)
        .order_by(DatasetVersion.version_number.desc())
        .first()
    )
    next_num = (max_v[0] if max_v else 0) + 1
    storage = get_storage()
    version_key = f"versions/{current_user.id}/{ds.id}/v{next_num}.csv"
    save_version_dataframe(transformed_df, version_key, storage)

    new_schema = infer_schema(transformed_df)
    new_prof = profile_dataset(transformed_df)

    new_ver = DatasetVersion(
        dataset_id=ds.id,
        version_number=next_num,
        label=f"{payload.strategy_name or 'Optimized'} (v{next_num})",
        storage_key=version_key,
        is_original=False,
        parent_version_id=source_version.id,
        row_count=int(len(transformed_df)),
        column_count=int(len(transformed_df.columns)),
        schema_json=new_schema,
        summary_json=result["after_summary"],
    )
    db.add(new_ver)
    db.flush()

    opt_run = OptimizationRun(
        dataset_id=ds.id,
        source_version_id=source_version.id,
        output_version_id=new_ver.id,
        status="completed",
        strategy_name=payload.strategy_name or "custom",
        config_json=payload.model_dump(),
        before_summary_json=result["before_summary"],
        after_summary_json=result["after_summary"],
        pipeline_summary_json=result["pipeline_summary"],
        warnings_json=result["warnings"],
    )
    db.add(opt_run)
    db.flush()

    for tr in result["transformations"]:
        db.add(
            TransformationRecord(
                optimization_run_id=opt_run.id,
                step_order=tr["step_order"],
                category=tr["category"],
                method=tr["method"],
                target_columns=tr["target_columns"],
                parameters_json=tr["parameters"],
                impact_json=tr["impact"],
            )
        )

    db.add(
        AnalysisResult(
            dataset_id=ds.id,
            version_id=new_ver.id,
            analysis_type="profile",
            config_json={"auto_after_optimization": True, "optimization_run_id": opt_run.id},
            result_json=new_prof,
        )
    )

    ds.active_version_id = new_ver.id
    ds.row_count = int(len(transformed_df))
    ds.column_count = int(len(transformed_df.columns))
    ds.schema_json = new_schema
    ds.health_score = new_prof["quality_score"]
    if target:
        ds.default_target_column = target

    db.commit()
    db.refresh(opt_run)
    db.refresh(new_ver)

    return {
        "optimization_run_id": opt_run.id,
        "dataset_id": ds.id,
        "active_version": {
            "id": new_ver.id,
            "version_number": new_ver.version_number,
            "label": new_ver.label,
            "row_count": new_ver.row_count,
            "column_count": new_ver.column_count,
        },
        "before_summary": result["before_summary"],
        "after_summary": result["after_summary"],
        "transformations": result["transformations"],
        "pipeline_summary": result["pipeline_summary"],
        "warnings": result["warnings"],
    }


@router.get("/{dataset_id}/optimization/history")
def get_optimization_history(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    runs = (
        db.query(OptimizationRun)
        .filter(OptimizationRun.dataset_id == ds.id)
        .order_by(OptimizationRun.created_at.desc())
        .all()
    )
    versions = (
        db.query(DatasetVersion)
        .filter(DatasetVersion.dataset_id == ds.id)
        .order_by(DatasetVersion.version_number.asc())
        .all()
    )
    return {
        "dataset_id": ds.id,
        "active_version_id": ds.active_version_id,
        "versions": [
            {
                "id": v.id,
                "version_number": v.version_number,
                "label": v.label,
                "is_original": v.is_original,
                "parent_version_id": v.parent_version_id,
                "row_count": v.row_count,
                "column_count": v.column_count,
                "summary_json": v.summary_json,
                "created_at": v.created_at,
            }
            for v in versions
        ],
        "runs": [
            {
                "id": r.id,
                "source_version_id": r.source_version_id,
                "output_version_id": r.output_version_id,
                "strategy_name": r.strategy_name,
                "status": r.status,
                "before_summary": r.before_summary_json,
                "after_summary": r.after_summary_json,
                "pipeline_summary": r.pipeline_summary_json,
                "warnings": r.warnings_json,
                "is_rolled_back": r.is_rolled_back,
                "created_at": r.created_at,
                "transformations": [
                    {
                        "id": t.id,
                        "step_order": t.step_order,
                        "category": t.category,
                        "method": t.method,
                        "target_columns": t.target_columns,
                        "parameters": t.parameters_json,
                        "impact": t.impact_json,
                    }
                    for t in r.transformations
                ],
            }
            for r in runs
        ],
    }


@router.post("/{dataset_id}/optimization/rollback")
def rollback_optimization(
    dataset_id: str,
    payload: OptimizationRollbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    target_ver = resolve_version(db, ds, payload.target_version_id)
    if target_ver.id != payload.target_version_id:
        raise HTTPException(404, "Target version not found for this dataset.")

    df, target_ver = load_dataset_df(db, ds, target_ver.id)
    prof = profile_dataset(df)

    # Mark runs that produced versions newer than target_ver as rolled back
    newer_versions = {
        v.id
        for v in ds.versions
        if v.version_number > target_ver.version_number
    }
    for run in ds.optimization_runs:
        if run.output_version_id in newer_versions:
            run.is_rolled_back = True
        elif run.output_version_id == target_ver.id:
            run.is_rolled_back = False

    ds.active_version_id = target_ver.id
    ds.row_count = target_ver.row_count
    ds.column_count = target_ver.column_count
    ds.schema_json = target_ver.schema_json
    ds.health_score = prof["quality_score"]
    db.commit()

    return {
        "dataset_id": ds.id,
        "active_version_id": target_ver.id,
        "active_version_label": target_ver.label,
        "health_score": ds.health_score,
        "row_count": ds.row_count,
        "column_count": ds.column_count,
    }


@router.get("/{dataset_id}/comparison")
def get_before_after_comparison(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    v0 = (
        db.query(DatasetVersion)
        .filter(DatasetVersion.dataset_id == ds.id, DatasetVersion.is_original.is_(True))
        .first()
    )
    if not v0:
        v0 = resolve_version(db, ds, None)

    active_ver = resolve_version(db, ds, ds.active_version_id)
    orig_df, _ = load_dataset_df(db, ds, v0.id)
    opt_df, _ = load_dataset_df(db, ds, active_ver.id)

    exps = (
        db.query(ModelExperiment)
        .filter(ModelExperiment.dataset_id == ds.id)
        .order_by(ModelExperiment.created_at.asc())
        .all()
    )
    baseline_exps = []
    optimized_exps = []
    for e in exps:
        if not e.metrics:
            continue
        item = {
            "id": e.id,
            "version_id": e.version_id,
            "experiment_role": e.experiment_role,
            "task_type": e.task_type,
            "model_name": e.model_name,
            "imbalance_method": e.imbalance_method,
            "primary_metric_name": e.metrics.primary_metric_name,
            "train_score": e.metrics.train_score,
            "validation_score": e.metrics.validation_score,
            "test_score": e.metrics.test_score,
            "cv_mean": e.metrics.cv_mean,
            "cv_std": e.metrics.cv_std,
            "generalization_gap": e.metrics.generalization_gap,
            "diagnosis": e.metrics.diagnosis,
            "validation_metrics": e.metrics.validation_metrics_json,
            "test_metrics": e.metrics.test_metrics_json,
        }
        if e.experiment_role == "baseline":
            baseline_exps.append(item)
        else:
            optimized_exps.append(item)

    fairness_rows = (
        db.query(FairnessResult)
        .filter(FairnessResult.dataset_id == ds.id)
        .order_by(FairnessResult.created_at.asc())
        .all()
    )
    fairness_history = [
        {
            "id": f.id,
            "version_id": f.version_id,
            "sensitive_column": f.sensitive_column,
            "result_json": f.result_json,
            "created_at": f.created_at,
        }
        for f in fairness_rows
    ]

    return build_before_after_comparison(
        original_df=orig_df,
        optimized_df=opt_df,
        target_column=ds.default_target_column,
        baseline_experiments=baseline_exps,
        optimized_experiments=optimized_exps,
        fairness_history=fairness_history,
        original_version_meta={"id": v0.id, "label": v0.label, "version_number": v0.version_number},
        optimized_version_meta={"id": active_ver.id, "label": active_ver.label, "version_number": active_ver.version_number},
    )
