from typing import Any
from pydantic import BaseModel, Field


class TransformationStep(BaseModel):
    category: str = Field(..., pattern="^(deduplication|missing_data|outliers|feature_processing|imbalance)$")
    method: str
    target_columns: list[str] = Field(default_factory=list)
    parameters: dict[str, Any] = Field(default_factory=dict)


class OptimizationConfigRequest(BaseModel):
    version_id: str | None = None
    preview_token: str | None = Field(None, max_length=2048)
    strategy_name: str = Field(default="custom", max_length=96)
    target_column: str | None = None
    task_type: str = Field(default="auto", pattern="^(auto|classification|regression)$")
    steps: list[TransformationStep] = Field(default_factory=list, max_length=32)
    accept_recommended: bool = False


class OptimizationRollbackRequest(BaseModel):
    target_version_id: str
