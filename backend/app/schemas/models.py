from typing import Any
from pydantic import BaseModel, Field


class TrainBaselineRequest(BaseModel):
    target_column: str
    task_type: str = Field(default="auto", pattern="^(auto|classification|regression)$")
    version_id: str | None = None
    cv_folds: int = Field(default=5, ge=2, le=10)
    test_size: float = Field(default=0.2, ge=0.1, le=0.4)
    val_size: float = Field(default=0.2, ge=0.1, le=0.4)
    random_seed: int = 42
    run_async: bool = True


class TrainModelsRequest(BaseModel):
    target_column: str
    task_type: str = Field(default="auto", pattern="^(auto|classification|regression)$")
    version_id: str | None = None
    models: list[str] = Field(default_factory=list)
    imbalance_method: str | None = Field(
        default=None,
        pattern="^(none|class_weight|random_oversampling|random_undersampling|smote|smotenc|adasyn)$",
    )
    hyperparameter_tuning: bool = False
    experiment_role: str = Field(default="optimized", pattern="^(baseline|optimized|diagnostic)$")
    cv_folds: int = Field(default=5, ge=2, le=10)
    test_size: float = Field(default=0.2, ge=0.1, le=0.4)
    val_size: float = Field(default=0.2, ge=0.1, le=0.4)
    random_seed: int = 42
    run_async: bool = True
    hyperparameters: dict[str, Any] = Field(default_factory=dict)
