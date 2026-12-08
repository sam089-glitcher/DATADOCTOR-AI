from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class ProfileRequest(BaseModel):
    version_id: str | None = None
    run_async: bool = False


class QualityRequest(BaseModel):
    version_id: str | None = None


class ImbalanceRequest(BaseModel):
    target_column: str
    version_id: str | None = None
    compare_resampling: bool = False
    resampling_methods: list[str] = Field(
        default_factory=lambda: ["class_weight", "random_oversampling", "random_undersampling", "smote"]
    )


class FairnessRequest(BaseModel):
    sensitive_column: str
    target_column: str | None = None
    experiment_id: str | None = None
    version_id: str | None = None
    positive_label: str | None = None


class JobOut(BaseModel):
    id: str
    dataset_id: str
    version_id: str | None = None
    job_type: str
    status: str
    progress: int
    stage_message: str | None = None
    result_ref_id: str | None = None
    result_json: dict[str, Any] | None = None
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None


class JobStatusOut(BaseModel):
    id: str
    job_type: str
    status: str
    progress: int
    stage_message: str | None = None
    result_ref_id: str | None = None
    error_message: str | None = None
