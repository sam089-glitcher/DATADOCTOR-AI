from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator, model_validator


class SplitOptions(BaseModel):
    split_strategy: Literal["random", "time", "group"] = "random"
    split_column: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def valid_column(self):
        if self.split_strategy != "random" and (not self.split_column or self.split_column == self.target_column):
            raise ValueError("Select a partition column other than the prediction target.")
        return self


class TrainBaselineRequest(SplitOptions):
    models: list[str] = Field(default_factory=list, max_length=8)
    target_column: str
    task_type: str = Field(default="auto", pattern="^(auto|classification|regression)$")
    version_id: str | None = None
    cv_folds: int = Field(default=5, ge=2, le=10)
    test_size: float = Field(default=0.2, ge=0.1, le=0.4)
    val_size: float = Field(default=0.2, ge=0.1, le=0.4)
    random_seed: int = Field(default=42, ge=0, le=4294967295)
    run_async: bool = True


class TrainModelsRequest(SplitOptions):
    target_column: str
    task_type: str = Field(default="auto", pattern="^(auto|classification|regression)$")
    version_id: str | None = None
    models: list[str] = Field(default_factory=list, max_length=8)
    imbalance_method: str | None = Field(
        default=None,
        pattern="^(none|class_weight|random_oversampling|random_undersampling|smote|smotenc|adasyn)$",
    )
    hyperparameter_tuning: bool = False
    experiment_role: str = Field(default="optimized", pattern="^(baseline|optimized|diagnostic)$")
    cv_folds: int = Field(default=5, ge=2, le=10)
    test_size: float = Field(default=0.2, ge=0.1, le=0.4)
    val_size: float = Field(default=0.2, ge=0.1, le=0.4)
    random_seed: int = Field(default=42, ge=0, le=4294967295)
    run_async: bool = True
    hyperparameters: dict[str, Any] = Field(default_factory=dict)

    @field_validator("hyperparameters")
    @classmethod
    def bounded_parameters(cls, params):
        maxima = {"C": 1e6, "max_depth": 32, "min_samples_leaf": 10000, "n_estimators": 500,
                  "learning_rate": 1, "subsample": 1, "alpha": 1e6}
        for name, value in params.items():
            if name not in maxima or type(value) not in (float, int) or not 0 < value <= maxima[name]:
                raise ValueError("Unsupported model parameter or value outside the compute budget.")
            if name in {"max_depth", "min_samples_leaf", "n_estimators"} and type(value) != int:
                raise ValueError("A positive integer is required.")
        return params
