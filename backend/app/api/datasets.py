import jwt
from app.core.config import settings
from datetime import datetime, timedelta, timezone
from io import BytesIO
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
import pandas as pd
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.workspaces import audit
from app.models.tenancy import DatasetScope
from app.core.security import workspace_datasets, get_current_user, get_owned_dataset, sanitize_filename
from app.core.storage import get_storage
from app.models.entities import Dataset, DatasetVersion, User, new_id
from app.schemas.dataset import (
    DatasetConfigUpdateRequest,
    DatasetOut,
    DatasetPreviewOut,
    DatasetVersionOut,
)
from app.services.exports import spreadsheet
from app.services.job_runner import load_dataset_df
from app.services.loader import infer_schema, preview_dataframe, read_and_validate_upload
from app.services.profiling import profile_dataset

router = APIRouter(prefix="/datasets", tags=["datasets"])


def _version_out(v: DatasetVersion) -> DatasetVersionOut:
    return DatasetVersionOut(
        id=v.id,
        version_number=v.version_number,
        label=v.label,
        is_original=v.is_original,
        parent_version_id=v.parent_version_id,
        row_count=v.row_count,
        column_count=v.column_count,
        summary_json=v.summary_json,
        created_at=v.created_at,
    )


def _dataset_out(ds: Dataset) -> DatasetOut:
    return DatasetOut(
        id=ds.id,
        name=ds.name,
        original_filename=ds.original_filename,
        file_format=ds.file_format,
        mime_type=ds.mime_type,
        file_hash=ds.file_hash,
        size_bytes=ds.size_bytes,
        encoding=ds.encoding,
        active_version_id=ds.active_version_id,
        row_count=ds.row_count,
        column_count=ds.column_count,
        columns_schema=ds.schema_json or [],
        default_target_column=ds.default_target_column,
        default_sensitive_column=ds.default_sensitive_column,
        default_task_type=ds.default_task_type,
        health_score=ds.health_score,
        duplicate_of_dataset_id=ds.duplicate_of_dataset_id,
        expires_at=ds.expires_at,
        created_at=ds.created_at,
        updated_at=ds.updated_at,
        versions=[_version_out(v) for v in ds.versions],
    )


@router.post("/upload", response_model=DatasetOut, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str | None = Form(None),
    target_column: str | None = Form(None),
    sensitive_column: str | None = Form(None),
    task_type: str = Form("auto"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if task_type not in {"auto", "classification", "regression"}:
        raise HTTPException(422, "task_type must be auto, classification, or regression.")

    content, df, orig_name, fmt, encoding, file_hash = await read_and_validate_upload(file)
    if target_column and target_column not in df.columns:
        raise HTTPException(422, f"Target column '{target_column}' was not found in dataset.")
    if sensitive_column and sensitive_column not in df.columns:
        raise HTTPException(422, f"Sensitive column '{sensitive_column}' was not found in dataset.")

    from app.services.plans import require
    require(db, current_user.organization_id, "datasets")
    require(db, current_user.organization_id, "storage_mb", len(content))

    # Duplicate content detection scoped to the selected workspace
    existing_dup = (
        workspace_datasets(db, current_user)
        .filter(Dataset.file_hash == file_hash)
        .order_by(Dataset.created_at.asc())
        .first()
    )

    dataset_id = new_id()
    safe_name = sanitize_filename(orig_name)
    raw_key = f"raw/{current_user.id}/{dataset_id}/{safe_name}"
    storage = get_storage()

    schema = infer_schema(df)
    initial_prof = profile_dataset(df)
    expires_at = datetime.now(timezone.utc) + timedelta(days=current_user.retention_days)

    ds = Dataset(
        id=dataset_id,
        user_id=current_user.id,
        name=(name.strip() if name and name.strip() else orig_name.rsplit(".", 1)[0])[:255],
        original_filename=safe_name,
        file_format=fmt,
        mime_type=file.content_type,
        file_hash=file_hash,
        size_bytes=len(content),
        encoding=encoding,
        raw_storage_key=raw_key,
        row_count=int(len(df)),
        column_count=int(len(df.columns)),
        schema_json=schema,
        default_target_column=target_column or None,
        default_sensitive_column=sensitive_column or None,
        default_task_type=task_type,
        health_score=initial_prof["quality_score"],
        duplicate_of_dataset_id=existing_dup.id if existing_dup else None,
        expires_at=expires_at,
    )
    db.add(ds)
    db.flush()

    db.add(DatasetScope(dataset_id=ds.id, workspace_id=current_user.workspace_id))
    audit(db, current_user, "Dataset uploaded", ds.id)
    v0 = DatasetVersion(
        dataset_id=ds.id,
        version_number=0,
        label="Original (v0)",
        storage_key=raw_key,
        is_original=True,
        row_count=int(len(df)),
        column_count=int(len(df.columns)),
        schema_json=schema,
        summary_json={
            "missing_cells": initial_prof["missing_cells"],
            "missing_pct": initial_prof["missing_pct"],
            "duplicate_rows": initial_prof["duplicate_rows"],
            "health_score": initial_prof["quality_score"],
        },
    )
    db.add(v0)
    db.flush()
    ds.active_version_id = v0.id

    from app.models.entities import AnalysisResult

    db.add(
        AnalysisResult(
            dataset_id=ds.id,
            version_id=v0.id,
            analysis_type="profile",
            config_json={"auto_on_upload": True},
            result_json=initial_prof,
        )
    )
    try:
        storage.put_bytes(raw_key, content, content_type=file.content_type or "application/octet-stream")
        db.commit()
    except Exception:
        db.rollback()
        storage.delete(raw_key)
        raise
    db.refresh(ds)
    return _dataset_out(ds)


@router.get("", response_model=list[DatasetOut])
def list_datasets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = (
        workspace_datasets(db, current_user)
        .order_by(Dataset.created_at.desc())
        .all()
    )
    return [_dataset_out(ds) for ds in items]


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    return _dataset_out(ds)


@router.patch("/{dataset_id}", response_model=DatasetOut)
def update_dataset_config(
    dataset_id: str,
    payload: DatasetConfigUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    col_names = {c["name"] for c in (ds.schema_json or [])}
    if payload.name is not None:
        ds.name = payload.name.strip()
    if payload.default_target_column is not None:
        if payload.default_target_column == "":
            ds.default_target_column = None
        else:
            if col_names and payload.default_target_column not in col_names:
                raise HTTPException(422, f"Target column '{payload.default_target_column}' does not exist.")
            ds.default_target_column = payload.default_target_column
    if payload.default_sensitive_column is not None:
        if payload.default_sensitive_column == "":
            ds.default_sensitive_column = None
        else:
            if col_names and payload.default_sensitive_column not in col_names:
                raise HTTPException(422, f"Sensitive column '{payload.default_sensitive_column}' does not exist.")
            ds.default_sensitive_column = payload.default_sensitive_column
    if payload.default_task_type is not None:
        ds.default_task_type = payload.default_task_type
    db.commit()
    db.refresh(ds)
    return _dataset_out(ds)


@router.get("/{dataset_id}/preview", response_model=DatasetPreviewOut)
def preview_dataset(
    dataset_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
    version_id: str | None = Query(None),
    search: str | None = Query(None),
    sort_by: str | None = Query(None),
    sort_dir: str = Query("asc"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    df, version = load_dataset_df(db, ds, version_id)
    prev = preview_dataframe(df, page=page, page_size=page_size, search=search, sort_by=sort_by, sort_dir=sort_dir)
    return DatasetPreviewOut(
        dataset_id=ds.id,
        version_id=version.id,
        version_label=version.label,
        **prev,
    )


@router.get("/{dataset_id}/download-link")
def download_link(dataset_id: str, version_id: str | None = None, current_user=Depends(get_current_user),
                  db: Session = Depends(get_db)):
    """The link is a short-lived shortcut. Redemption still requires workspace access."""
    from app.services.job_runner import resolve_version
    ds = get_owned_dataset(dataset_id, current_user, db)
    version = resolve_version(db, ds, version_id)
    expires = datetime.now(timezone.utc) + timedelta(minutes=5)
    token = jwt.encode({"aud": "private-export", "exp": expires, "sub": current_user.id,
                        "workspace": current_user.workspace_id, "dataset": ds.id, "version": version.id},
                       settings.secret_key, algorithm=settings.jwt_algorithm)
    return {"path": f"/api/v1/datasets/{dataset_id}/exports/{token}", "expires_at": expires}


@router.get("/{dataset_id}/exports/{ticket}")
def redeem(dataset_id: str, ticket: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        claims = jwt.decode(ticket, settings.secret_key, audience="private-export",
                            algorithms=[settings.jwt_algorithm], options={"require": ["exp", "version"]})
    except jwt.InvalidTokenError:
        raise HTTPException(403, "Invalid or expired export.") from None
    if (claims.get("sub"), claims.get("workspace"), claims.get("dataset")) != (
            current_user.id, current_user.workspace_id, dataset_id):
        raise HTTPException(403, "Invalid or expired export.")
    return download_dataset(dataset_id, claims["version"], "csv", current_user, db)


@router.get("/{dataset_id}/download")
def download_dataset(
    dataset_id: str,
    version_id: str | None = Query(None),
    export_format: str = Query("csv", pattern="^(csv|xlsx|json)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    df, version = load_dataset_df(db, ds, version_id)
    stem = sanitize_filename(ds.name)
    suffix_label = "original" if version.is_original else f"v{version.version_number}"

    if export_format == "csv":
        data = spreadsheet(df).to_csv(index=False).encode("utf-8")
        media = "text/csv"
        filename = f"{stem}_{suffix_label}.csv"
    elif export_format == "xlsx":
        buf = BytesIO()
        spreadsheet(df).to_excel(buf, index=False, engine="openpyxl")
        data = buf.getvalue()
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        filename = f"{stem}_{suffix_label}.xlsx"
    else:
        data = df.to_json(orient="records", indent=2, date_format="iso").encode("utf-8")
        media = "application/json"
        filename = f"{stem}_{suffix_label}.json"

    return StreamingResponse(
        BytesIO(data),
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete("/{dataset_id}", status_code=status.HTTP_200_OK)
def delete_dataset(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = get_owned_dataset(dataset_id, current_user, db)
    from app.services.lifecycle import commit_removal
    from app.models.entities import AnalysisJob
    if current_user.role not in {"owner", "administrator"}:
        raise HTTPException(403, "Only a workspace administrator can delete a dataset.")
    # Block concurrent foreign key inserts before collecting all referenced objects.
    ds = db.query(Dataset).filter_by(id=ds.id).with_for_update().first()
    if not ds:
        raise HTTPException(404, "Dataset not found.")
    if db.query(AnalysisJob.id).filter(AnalysisJob.dataset_id == dataset_id,
                                      AnalysisJob.status.in_(["pending", "running"])).first():
        raise HTTPException(409, "Wait for active jobs to finish before deleting this dataset.")
    keys = {ds.raw_storage_key, *(report.storage_key for report in ds.reports)}
    for version in ds.versions:
        keys.add(version.storage_key)
        if not version.is_original:
            keys.add(version.storage_key + ".meta.json")
    audit(db, current_user, "Dataset deleted", ds.id)
    db.delete(ds)
    pending = commit_removal(db, keys)
    return {"deleted": True, "dataset_id": dataset_id, "cleanup_pending": pending}
