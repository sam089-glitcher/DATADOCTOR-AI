from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class ColumnSchemaOut(BaseModel):
    name: str
    inferred_type: str
    pandas_dtype: str
    nullable: bool
    non_null_count: int
    null_count: int
    unique_count: int
    sample_values: list[Any] = []


class DatasetVersionOut(BaseModel):
    id: str
    version_number: int
    label: str
    is_original: bool
    parent_version_id: str | None = None
    row_count: int
    column_count: int
    summary_json: dict[str, Any] | None = None
    created_at: datetime


class DatasetOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    name: str
    original_filename: str
    file_format: str
    mime_type: str | None = None
    file_hash: str
    size_bytes: int
    encoding: str | None = None
    active_version_id: str | None = None
    row_count: int
    column_count: int
    columns_schema: list[dict[str, Any]] = Field(serialization_alias="schema_json")
    default_target_column: str | None = None
    default_sensitive_column: str | None = None
    default_task_type: str
    health_score: float | None = None
    duplicate_of_dataset_id: str | None = None
    expires_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    versions: list[DatasetVersionOut] = []


class DatasetPreviewOut(BaseModel):
    dataset_id: str
    version_id: str
    version_label: str
    page: int
    page_size: int
    total_rows: int
    total_pages: int
    columns: list[dict[str, Any]]
    rows: list[dict[str, Any]]


class DatasetConfigUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    default_target_column: str | None = None
    default_sensitive_column: str | None = None
    default_task_type: str | None = Field(default=None, pattern="^(auto|classification|regression)$")
