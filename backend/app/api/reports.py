from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, get_owned_dataset, sanitize_filename
from app.core.storage import get_storage
from app.models.entities import (
    AnalysisResult,
    DatasetVersion,
    FairnessResult,
    ModelExperiment,
    OptimizationRun,
    Report,
    User,
    new_id,
)
from app.schemas.reports import AssistantExplainRequest, GenerateReportRequest
from app.services.assistant import generate_assistant_explanation
from app.services.comparison import build_before_after_comparison
from app.services.fairness import analyze_fairness
from app.services.imbalance import analyze_imbalance
from app.services.job_runner import load_dataset_df, resolve_version
from app.services.profiling import profile_dataset
from app.services.reports import build_report_payload, render_report_bytes

router = APIRouter(tags=["reports_and_assistant"])


def _latest_analysis(db: Session, dataset_id: str, analysis_type: str) -> dict | None:
    row = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.dataset_id == dataset_id, AnalysisResult.analysis_type == analysis_type)
        .order_by(AnalysisResult.created_at.desc())
        .first()
    )
    return row.result_json if row else None


@router.post("/datasets/{dataset_id}/reports", status_code=201)
def generate_report(
    dataset_id: str,
    payload: GenerateReportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    df, version = load_dataset_df(db, ds, payload.version_id)

    rtype = payload.report_type
    content_data: dict = {}
    recommendations: list[str] = []

    if rtype in {"profiling", "quality"}:
        prof = profile_dataset(df)
        content_data = prof
        if prof["missing_cells"] > 0:
            recommendations.append(f"Impute {prof['missing_cells']} missing cells using train-split-fitted strategies.")
        if prof["duplicate_rows"] > 0:
            recommendations.append(f"Review and remove {prof['duplicate_rows']} exact duplicate rows.")
        if prof["outliers"]:
            recommendations.append("Inspect IQR/MAD outlier columns and apply Winsorization or RobustScaler where appropriate.")
    elif rtype == "imbalance":
        if not ds.default_target_column:
            raise HTTPException(422, "Set or select a target column on the dataset before generating an imbalance report.")
        imb = _latest_analysis(db, ds.id, "imbalance") or analyze_imbalance(df, ds.default_target_column)
        content_data = imb or {}
        recommendations = (imb or {}).get("recommendations", [])
    elif rtype == "fairness":
        fair_row = (
            db.query(FairnessResult)
            .filter(FairnessResult.dataset_id == ds.id)
            .order_by(FairnessResult.created_at.desc())
            .first()
        )
        if fair_row:
            content_data = fair_row.result_json
        elif ds.default_sensitive_column:
            content_data = analyze_fairness(df, ds.default_target_column, ds.default_sensitive_column)
        else:
            raise HTTPException(422, "Run Fairness Analysis with a sensitive column before generating a fairness report.")
        recommendations = content_data.get("recommendations", [])
    elif rtype == "diagnostics":
        exps = (
            db.query(ModelExperiment)
            .filter(ModelExperiment.dataset_id == ds.id)
            .order_by(ModelExperiment.created_at.desc())
            .all()
        )
        if not exps:
            raise HTTPException(422, "Train at least one ML model before generating a diagnostics report.")
        models_out = []
        for e in exps:
            if e.metrics:
                models_out.append(
                    {
                        "model_name": e.model_name,
                        "role": e.experiment_role,
                        "task_type": e.task_type,
                        "train_score": e.metrics.train_score,
                        "validation_score": e.metrics.validation_score,
                        "test_score": e.metrics.test_score,
                        "cv_mean": e.metrics.cv_mean,
                        "cv_std": e.metrics.cv_std,
                        "diagnosis": e.metrics.diagnosis,
                        "explanation": e.metrics.diagnosis_explanation,
                    }
                )
        content_data = {"experiments": models_out}
        recommendations = exps[0].metrics.recommendations_json if exps[0].metrics else []
    elif rtype == "optimization":
        runs = (
            db.query(OptimizationRun)
            .filter(OptimizationRun.dataset_id == ds.id)
            .order_by(OptimizationRun.created_at.desc())
            .all()
        )
        content_data = {
            "runs": [
                {
                    "id": r.id,
                    "strategy_name": r.strategy_name,
                    "before_summary": r.before_summary_json,
                    "after_summary": r.after_summary_json,
                    "pipeline_summary": r.pipeline_summary_json,
                    "warnings": r.warnings_json,
                    "is_rolled_back": r.is_rolled_back,
                }
                for r in runs
            ]
        }
        recommendations = ["Validate optimization gains by retraining downstream models and checking the comparison view."]
    elif rtype == "comparison":
        v0 = (
            db.query(DatasetVersion)
            .filter(DatasetVersion.dataset_id == ds.id, DatasetVersion.is_original.is_(True))
            .first()
        ) or version
        orig_df, _ = load_dataset_df(db, ds, v0.id)
        exps = db.query(ModelExperiment).filter(ModelExperiment.dataset_id == ds.id).all()
        base_exps = [
            {
                "task_type": e.task_type,
                "model_name": e.model_name,
                "validation_score": e.metrics.validation_score,
                "test_score": e.metrics.test_score,
                "cv_mean": e.metrics.cv_mean,
                "cv_std": e.metrics.cv_std,
                "generalization_gap": e.metrics.generalization_gap,
                "validation_metrics": e.metrics.validation_metrics_json,
                "test_metrics": e.metrics.test_metrics_json,
            }
            for e in exps
            if e.metrics and e.experiment_role == "baseline"
        ]
        opt_exps = [
            {
                "task_type": e.task_type,
                "model_name": e.model_name,
                "validation_score": e.metrics.validation_score,
                "test_score": e.metrics.test_score,
                "cv_mean": e.metrics.cv_mean,
                "cv_std": e.metrics.cv_std,
                "generalization_gap": e.metrics.generalization_gap,
                "validation_metrics": e.metrics.validation_metrics_json,
                "test_metrics": e.metrics.test_metrics_json,
            }
            for e in exps
            if e.metrics and e.experiment_role != "baseline"
        ]
        f_rows = db.query(FairnessResult).filter(FairnessResult.dataset_id == ds.id).order_by(FairnessResult.created_at.asc()).all()
        content_data = build_before_after_comparison(
            orig_df,
            df,
            ds.default_target_column,
            base_exps,
            opt_exps,
            [{"sensitive_column": f.sensitive_column, "result_json": f.result_json} for f in f_rows],
            {"id": v0.id, "label": v0.label, "version_number": v0.version_number},
            {"id": version.id, "label": version.label, "version_number": version.version_number},
        )
        recommendations = content_data.get("tradeoffs", []) + content_data.get("warnings", [])

    report_payload = build_report_payload(
        report_type=rtype,
        dataset_meta={
            "id": ds.id,
            "name": ds.name,
            "original_filename": ds.original_filename,
            "file_format": ds.file_format,
            "row_count": ds.row_count,
            "column_count": ds.column_count,
            "default_target_column": ds.default_target_column,
            "default_sensitive_column": ds.default_sensitive_column,
            "default_task_type": ds.default_task_type,
        },
        version_meta={
            "id": version.id,
            "label": version.label,
            "row_count": version.row_count,
            "column_count": version.column_count,
        },
        content_data=content_data,
        recommendations=recommendations,
        title=payload.title,
    )

    raw_bytes, media_type, ext = render_report_bytes(report_payload, payload.report_format)
    report_id = new_id()
    storage_key = f"reports/{current_user.id}/{ds.id}/{report_id}.{ext}"
    storage = get_storage()
    storage.put_bytes(storage_key, raw_bytes, content_type=media_type)

    rep = Report(
        id=report_id,
        user_id=current_user.id,
        dataset_id=ds.id,
        version_id=version.id,
        report_type=rtype,
        report_format=ext,
        title=report_payload["report_title"],
        storage_key=storage_key,
        size_bytes=len(raw_bytes),
        metadata_json={"version_label": version.label},
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)

    return {
        "id": rep.id,
        "dataset_id": rep.dataset_id,
        "report_type": rep.report_type,
        "report_format": rep.report_format,
        "title": rep.title,
        "size_bytes": rep.size_bytes,
        "created_at": rep.created_at,
    }


@router.get("/datasets/{dataset_id}/reports")
def list_reports(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    rows = (
        db.query(Report)
        .filter(Report.dataset_id == ds.id, Report.user_id == current_user.id)
        .order_by(Report.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "dataset_id": r.dataset_id,
            "version_id": r.version_id,
            "report_type": r.report_type,
            "report_format": r.report_format,
            "title": r.title,
            "size_bytes": r.size_bytes,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/reports/{report_id}/download")
def download_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rep = db.query(Report).filter(Report.id == report_id, Report.user_id == current_user.id).first()
    if not rep:
        raise HTTPException(404, "Report not found.")
    storage = get_storage()
    data = storage.get_bytes(rep.storage_key)
    media_map = {
        "pdf": "application/pdf",
        "csv": "text/csv",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "json": "application/json",
    }
    safe_title = sanitize_filename(rep.title)
    return StreamingResponse(
        BytesIO(data),
        media_type=media_map.get(rep.report_format, "application/octet-stream"),
        headers={"Content-Disposition": f'attachment; filename="{safe_title}.{rep.report_format}"'},
    )


@router.post("/datasets/{dataset_id}/assistant/explain")
def explain_dataset_results(
    dataset_id: str,
    payload: AssistantExplainRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    version = resolve_version(db, ds, payload.version_id)

    prof = _latest_analysis(db, ds.id, "profile") or _latest_analysis(db, ds.id, "quality")
    if not prof:
        df, _ = load_dataset_df(db, ds, version.id)
        prof = profile_dataset(df)

    imb = _latest_analysis(db, ds.id, "imbalance")
    fair_row = (
        db.query(FairnessResult)
        .filter(FairnessResult.dataset_id == ds.id)
        .order_by(FairnessResult.created_at.desc())
        .first()
    )
    fair = fair_row.result_json if fair_row else None

    exps = (
        db.query(ModelExperiment)
        .filter(ModelExperiment.dataset_id == ds.id)
        .order_by(ModelExperiment.created_at.desc())
        .all()
    )
    best_model = None
    base_exps = []
    opt_exps = []
    for e in exps:
        if not e.metrics:
            continue
        item = {
            "model_name": e.model_name,
            "experiment_role": e.experiment_role,
            "task_type": e.task_type,
            "primary_metric_name": e.metrics.primary_metric_name,
            "train_score": e.metrics.train_score,
            "validation_score": e.metrics.validation_score,
            "test_score": e.metrics.test_score,
            "cv_mean": e.metrics.cv_mean,
            "cv_std": e.metrics.cv_std,
            "generalization_gap": e.metrics.generalization_gap,
            "diagnosis": e.metrics.diagnosis,
            "diagnosis_explanation": e.metrics.diagnosis_explanation,
            "recommendations": e.metrics.recommendations_json,
            "validation_metrics": e.metrics.validation_metrics_json,
            "test_metrics": e.metrics.test_metrics_json,
        }
        if best_model is None or (item["validation_score"] or -9999) > (best_model.get("validation_score") or -9999):
            best_model = item
        if e.experiment_role == "baseline":
            base_exps.append(item)
        else:
            opt_exps.append(item)

    comp = None
    if base_exps or opt_exps:
        v0 = (
            db.query(DatasetVersion)
            .filter(DatasetVersion.dataset_id == ds.id, DatasetVersion.is_original.is_(True))
            .first()
        ) or version
        orig_df, _ = load_dataset_df(db, ds, v0.id)
        opt_df, _ = load_dataset_df(db, ds, version.id)
        comp = build_before_after_comparison(
            orig_df,
            opt_df,
            ds.default_target_column,
            base_exps,
            opt_exps,
            [],
            {"id": v0.id, "label": v0.label},
            {"id": version.id, "label": version.label},
        )

    context = {
        "dataset": {
            "id": ds.id,
            "name": ds.name,
            "row_count": ds.row_count,
            "column_count": ds.column_count,
            "target_column": ds.default_target_column,
            "sensitive_column": ds.default_sensitive_column,
        },
        "profile": prof,
        "imbalance": imb,
        "fairness": fair,
        "diagnostics": {"best_model": best_model},
        "comparison": comp,
    }
    return generate_assistant_explanation(context, focus_area=payload.focus_area, question=payload.question)
