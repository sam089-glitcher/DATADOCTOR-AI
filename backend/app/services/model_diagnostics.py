from app.services.partitions import Partitions, partition_key
from typing import Any, Callable
import warnings
from imblearn.over_sampling import ADASYN, RandomOverSampler, SMOTE, SMOTENC
from imblearn.pipeline import Pipeline as ImbPipeline
from imblearn.under_sampling import RandomUnderSampler
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Lasso, LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import (
    RandomizedSearchCV,
    cross_validate,
    learning_curve,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, OrdinalEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor


def _clean_float(val: Any, digits: int = 4) -> float | None:
    try:
        if val is None or pd.isna(val):
            return None
        f = float(val)
        if not np.isfinite(f):
            return None
        return round(f, digits)
    except Exception:
        return None


def _xgb_available() -> bool:
    try:
        import xgboost  # noqa: F401
        return True
    except ImportError:
        return False


def infer_task_type(df: pd.DataFrame, target: str, requested: str = "auto") -> str:
    if requested in {"classification", "regression"}:
        return requested
    y = df[target].dropna()
    if pd.api.types.is_bool_dtype(y) or not pd.api.types.is_numeric_dtype(y):
        return "classification"
    nunique = int(y.nunique())
    if nunique <= 15 and ((y % 1) == 0).all():
        return "classification"
    return "regression"


def _build_estimator(
    model_key: str,
    task_type: str,
    imbalance_method: str | None,
    hyperparams: dict[str, Any],
    random_state: int,
):
    use_cw = "balanced" if imbalance_method == "class_weight" else None
    if task_type == "classification":
        if model_key == "logistic_regression":
            return LogisticRegression(
                C=float(hyperparams.get("C", 1.0)),
                max_iter=1000,
                class_weight=use_cw,
                random_state=random_state,
            )
        if model_key == "decision_tree":
            return DecisionTreeClassifier(
                max_depth=hyperparams.get("max_depth", 6),
                min_samples_leaf=int(hyperparams.get("min_samples_leaf", 3)),
                class_weight=use_cw,
                random_state=random_state,
            )
        if model_key == "random_forest":
            return RandomForestClassifier(
                n_estimators=int(hyperparams.get("n_estimators", 120)),
                max_depth=hyperparams.get("max_depth", 10),
                min_samples_leaf=int(hyperparams.get("min_samples_leaf", 2)),
                class_weight=use_cw,
                random_state=random_state,
                n_jobs=1,
            )
        if model_key == "gradient_boosting":
            return GradientBoostingClassifier(
                n_estimators=int(hyperparams.get("n_estimators", 100)),
                learning_rate=float(hyperparams.get("learning_rate", 0.1)),
                max_depth=int(hyperparams.get("max_depth", 3)),
                random_state=random_state,
            )
        if model_key == "xgboost":
            if not _xgb_available():
                raise ValueError("xgboost is not installed.")
            from xgboost import XGBClassifier

            return XGBClassifier(
                n_estimators=int(hyperparams.get("n_estimators", 120)),
                learning_rate=float(hyperparams.get("learning_rate", 0.1)),
                max_depth=int(hyperparams.get("max_depth", 4)),
                subsample=float(hyperparams.get("subsample", 0.9)),
                eval_metric="logloss",
                random_state=random_state,
                n_jobs=1,
            )
        raise ValueError(f"Unsupported classification model: {model_key}")

    # Regression
    if model_key == "linear_regression":
        return LinearRegression()
    if model_key == "ridge":
        return Ridge(alpha=float(hyperparams.get("alpha", 1.0)), random_state=random_state)
    if model_key == "lasso":
        return Lasso(alpha=float(hyperparams.get("alpha", 0.1)), max_iter=5000, random_state=random_state)
    if model_key == "decision_tree_regressor":
        return DecisionTreeRegressor(
            max_depth=hyperparams.get("max_depth", 6),
            min_samples_leaf=int(hyperparams.get("min_samples_leaf", 3)),
            random_state=random_state,
        )
    if model_key == "random_forest_regressor":
        return RandomForestRegressor(
            n_estimators=int(hyperparams.get("n_estimators", 120)),
            max_depth=hyperparams.get("max_depth", 10),
            min_samples_leaf=int(hyperparams.get("min_samples_leaf", 2)),
            random_state=random_state,
            n_jobs=1,
        )
    if model_key == "gradient_boosting_regressor":
        return GradientBoostingRegressor(
            n_estimators=int(hyperparams.get("n_estimators", 100)),
            learning_rate=float(hyperparams.get("learning_rate", 0.1)),
            max_depth=int(hyperparams.get("max_depth", 3)),
            random_state=random_state,
        )
    if model_key == "xgboost_regressor":
        if not _xgb_available():
            raise ValueError("xgboost is not installed.")
        from xgboost import XGBRegressor

        return XGBRegressor(
            n_estimators=int(hyperparams.get("n_estimators", 120)),
            learning_rate=float(hyperparams.get("learning_rate", 0.1)),
            max_depth=int(hyperparams.get("max_depth", 4)),
            random_state=random_state,
            n_jobs=1,
        )
    raise ValueError(f"Unsupported regression model: {model_key}")


def _param_distributions(model_key: str) -> dict[str, list[Any]]:
    return {
        "logistic_regression": {"model__C": [0.05, 0.2, 1.0, 5.0]},
        "decision_tree": {"model__max_depth": [3, 5, 8, None], "model__min_samples_leaf": [1, 3, 6]},
        "random_forest": {"model__n_estimators": [80, 140], "model__max_depth": [5, 10, None], "model__min_samples_leaf": [1, 3, 5]},
        "gradient_boosting": {"model__n_estimators": [80, 120], "model__learning_rate": [0.05, 0.1], "model__max_depth": [2, 3, 4]},
        "xgboost": {"model__n_estimators": [80, 140], "model__learning_rate": [0.05, 0.1], "model__max_depth": [3, 5]},
        "ridge": {"model__alpha": [0.1, 1.0, 10.0, 50.0]},
        "lasso": {"model__alpha": [0.01, 0.1, 1.0, 5.0]},
        "decision_tree_regressor": {"model__max_depth": [3, 5, 8, None], "model__min_samples_leaf": [1, 3, 6]},
        "random_forest_regressor": {"model__n_estimators": [80, 140], "model__max_depth": [5, 10, None], "model__min_samples_leaf": [1, 3, 5]},
        "gradient_boosting_regressor": {"model__n_estimators": [80, 120], "model__learning_rate": [0.05, 0.1], "model__max_depth": [2, 3, 4]},
        "xgboost_regressor": {"model__n_estimators": [80, 140], "model__learning_rate": [0.05, 0.1], "model__max_depth": [3, 5]},
    }.get(model_key, {})


def _build_pipeline(
    X: pd.DataFrame,
    y_train: np.ndarray,
    model_key: str,
    task_type: str,
    imbalance_method: str | None,
    hyperparams: dict[str, Any],
    random_state: int,
):
    numeric_cols = X.select_dtypes(include=np.number).columns.tolist()
    categorical_cols = [c for c in X.columns if c not in numeric_cols]
    width = len(numeric_cols) + sum(min(60, X[col].nunique() + 1) for col in categorical_cols)
    if width * len(X) > 5_000_000:
        raise ValueError("Encoded feature matrix exceeds training budget.")
    estimator = _build_estimator(model_key, task_type, imbalance_method, hyperparams, random_state)

    steps: list[tuple[str, Any]] = []
    step_names: list[str] = []

    if task_type == "classification" and imbalance_method == "smotenc" and numeric_cols and categorical_cols:
        pre = ColumnTransformer(
            [
                ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric_cols),
                ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")), ("ord", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1))]), categorical_cols),
            ],
            remainder="drop",
        )
        steps.append(("preprocess", pre))
        step_names.append("ColumnTransformer(median+StandardScaler, most_frequent+OrdinalEncoder)")
        min_count = min(Counter(y_train).values()) if len(y_train) else 0
        if min_count >= 2:
            k_nb = min(5, min_count - 1)
            cat_indices = list(range(len(numeric_cols), len(numeric_cols) + len(categorical_cols)))
            steps.append(("resampler", SMOTENC(categorical_features=cat_indices, k_neighbors=k_nb, random_state=random_state)))
            step_names.append(f"SMOTENC(k_neighbors={k_nb}, train_only)")
        steps.append(("model", estimator))
        step_names.append(estimator.__class__.__name__)
        return ImbPipeline(steps), step_names

    transformers = []
    if numeric_cols:
        transformers.append(
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric_cols)
        )
    if categorical_cols:
        transformers.append(
            ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")), ("ohe", OneHotEncoder(handle_unknown="ignore", max_categories=60, sparse_output=False))]), categorical_cols)
        )
    pre = ColumnTransformer(transformers, remainder="drop")
    steps.append(("preprocess", pre))
    step_names.append("ColumnTransformer(median+StandardScaler, most_frequent+OneHotEncoder)")

    if task_type == "classification" and imbalance_method and imbalance_method not in {"none", "class_weight"}:
        min_count = min(Counter(y_train).values()) if len(y_train) else 0
        if imbalance_method == "random_oversampling":
            steps.append(("resampler", RandomOverSampler(random_state=random_state)))
            step_names.append("RandomOverSampler(train_only)")
        elif imbalance_method == "random_undersampling":
            steps.append(("resampler", RandomUnderSampler(random_state=random_state)))
            step_names.append("RandomUnderSampler(train_only)")
        elif imbalance_method in {"smote", "smotenc"} and min_count >= 2:
            k_nb = min(5, min_count - 1)
            steps.append(("resampler", SMOTE(k_neighbors=k_nb, random_state=random_state)))
            step_names.append(f"SMOTE(k_neighbors={k_nb}, train_only)")
        elif imbalance_method == "adasyn" and min_count >= 3:
            k_nb = min(5, min_count - 1)
            steps.append(("resampler", ADASYN(n_neighbors=k_nb, random_state=random_state)))
            step_names.append(f"ADASYN(n_neighbors={k_nb}, train_only)")

    steps.append(("model", estimator))
    step_names.append(estimator.__class__.__name__)
    return (ImbPipeline(steps) if len(steps) > 2 else Pipeline(steps)), step_names


def _compute_classification_metrics(
    fitted_pipe,
    X_split: pd.DataFrame,
    y_split: np.ndarray,
    class_labels: list[str],
    include_confusion: bool = False,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    preds = fitted_pipe.predict(X_split)
    metrics: dict[str, Any] = {
        "accuracy": _clean_float(accuracy_score(y_split, preds)),
        "balanced_accuracy": _clean_float(balanced_accuracy_score(y_split, preds)),
        "precision_macro": _clean_float(precision_score(y_split, preds, average="macro", zero_division=0)),
        "recall_macro": _clean_float(recall_score(y_split, preds, average="macro", zero_division=0)),
        "f1_macro": _clean_float(f1_score(y_split, preds, average="macro", zero_division=0)),
        "precision_weighted": _clean_float(precision_score(y_split, preds, average="weighted", zero_division=0)),
        "recall_weighted": _clean_float(recall_score(y_split, preds, average="weighted", zero_division=0)),
        "f1_weighted": _clean_float(f1_score(y_split, preds, average="weighted", zero_division=0)),
    }

    if hasattr(fitted_pipe, "predict_proba"):
        try:
            probs = fitted_pipe.predict_proba(X_split)
            if len(class_labels) == 2 and probs.shape[1] == 2:
                if len(np.unique(y_split)) == 2:
                    metrics["roc_auc"] = _clean_float(roc_auc_score(y_split, probs[:, 1]))
                    metrics["pr_auc"] = _clean_float(average_precision_score(y_split, probs[:, 1]))
            elif len(class_labels) > 2 and len(np.unique(y_split)) == len(class_labels):
                metrics["roc_auc"] = _clean_float(roc_auc_score(y_split, probs, multi_class="ovr", average="macro"))
        except Exception:
            pass

    cm_data = None
    if include_confusion:
        cm = confusion_matrix(y_split, preds, labels=list(range(len(class_labels))))
        cm_data = {"labels": class_labels, "matrix": cm.tolist()}
    return metrics, cm_data


def _compute_regression_metrics(fitted_pipe, X_split: pd.DataFrame, y_split: np.ndarray) -> dict[str, Any]:
    preds = fitted_pipe.predict(X_split)
    mse = float(mean_squared_error(y_split, preds))
    return {
        "mae": _clean_float(mean_absolute_error(y_split, preds)),
        "mse": _clean_float(mse),
        "rmse": _clean_float(np.sqrt(mse)),
        "r2": _clean_float(r2_score(y_split, preds)),
    }


def _extract_feature_importance_and_shap(
    fitted_pipe,
    X_sample: pd.DataFrame,
    task_type: str,
) -> list[dict[str, Any]]:
    try:
        pre = fitted_pipe.named_steps["preprocess"]
        model = fitted_pipe.named_steps["model"]
        feature_names = list(pre.get_feature_names_out())
        cleaned_names = [n.split("__", 1)[-1] for n in feature_names]

        # Try SHAP first on a bounded sample when tree or linear model is used
        shap_vals_mean = None
        try:
            import shap

            X_trans = pre.transform(X_sample.head(100))
            if hasattr(X_trans, "toarray"):
                X_trans = X_trans.toarray()
            if hasattr(model, "feature_importances_") and model.__class__.__name__ != "GradientBoostingClassifier" or model.__class__.__name__ in {
                "RandomForestClassifier",
                "RandomForestRegressor",
                "DecisionTreeClassifier",
                "DecisionTreeRegressor",
                "XGBClassifier",
                "XGBRegressor",
            }:
                explainer = shap.TreeExplainer(model)
                sv = explainer.shap_values(X_trans)
                if isinstance(sv, list):
                    sv_arr = np.mean([np.abs(s) for s in sv], axis=0)
                elif getattr(sv, "ndim", 2) == 3:
                    sv_arr = np.mean(np.abs(sv), axis=2)
                else:
                    sv_arr = np.abs(sv)
                shap_vals_mean = np.mean(sv_arr, axis=0)
        except Exception:
            shap_vals_mean = None

        raw_importance = None
        method_used = "model_importance"
        if shap_vals_mean is not None and len(shap_vals_mean) == len(cleaned_names):
            raw_importance = shap_vals_mean
            method_used = "shap_mean_abs"
        elif hasattr(model, "feature_importances_"):
            raw_importance = np.asarray(model.feature_importances_, dtype=float)
        elif hasattr(model, "coef_"):
            coef = np.asarray(model.coef_, dtype=float)
            raw_importance = np.mean(np.abs(coef), axis=0) if coef.ndim > 1 else np.abs(coef)

        if raw_importance is None or len(raw_importance) != len(cleaned_names):
            return []

        total = float(np.sum(raw_importance)) or 1.0
        items = []
        for i in range(len(cleaned_names)):
            val = _clean_float(raw_importance[i], 5)
            pct = _clean_float(raw_importance[i] / total * 100, 2)
            if val is not None and pct is not None:
                items.append(
                    {
                        "feature": cleaned_names[i],
                        "importance": val,
                        "normalized_pct": pct,
                        "method": method_used,
                    }
                )
        items.sort(key=lambda x: x["importance"], reverse=True)
        return items[:15]
    except Exception:
        return []


def _diagnose_bias_variance(
    task_type: str,
    train_score: float,
    val_score: float,
    cv_mean: float,
    cv_std: float,
    learning_curve_points: list[dict[str, Any]],
) -> tuple[str, str, list[str]]:
    gap = train_score - val_score
    low_threshold = 0.60 if task_type == "classification" else 0.40
    moderate_threshold = 0.72 if task_type == "classification" else 0.55

    lc_improving = False
    if len(learning_curve_points) >= 2:
        lc_improving = (learning_curve_points[-1]["val_mean"] - learning_curve_points[0]["val_mean"]) > 0.04

    high_bias = train_score < low_threshold and val_score < low_threshold
    high_variance = gap > 0.12 or cv_std > 0.08 or (train_score >= moderate_threshold and gap > 0.09)

    if high_bias and high_variance:
        diagnosis = "mixed_bias_variance"
        explanation = (
            f"Training score ({train_score:.3f}) is constrained while the train-validation gap ({gap:.3f}) and CV spread (std={cv_std:.3f}) remain substantial. "
            "Neither training fit nor generalization stability is strong yet."
        )
        recs = [
            "Engineer more informative features and address missingness/noisy labels before tuning complexity.",
            "Compare regularized linear models with constrained tree ensembles using stratified/K-fold CV.",
            "Inspect high-cardinality or collinear columns and test variance-threshold or feature selection.",
        ]
    elif high_bias:
        diagnosis = "high_bias"
        explanation = (
            f"Both training ({train_score:.3f}) and validation ({val_score:.3f}) scores are low with a narrow gap ({gap:.3f}), "
            "indicating underfitting under the current features and model capacity."
        )
        recs = [
            "Evaluate higher-capacity models such as Gradient Boosting, Random Forest, or XGBoost.",
            "Perform domain-specific feature engineering (interactions, ratios, nonlinear encodings).",
            "Relax excessive regularization (e.g., increase max_depth or C, decrease Lasso/Ridge alpha).",
            "Verify target signal quality and ensure key predictive features are not dropped or corrupted.",
        ]
    elif high_variance:
        diagnosis = "high_variance"
        explanation = (
            f"Training performance ({train_score:.3f}) substantially exceeds validation ({val_score:.3f}) with generalization gap {gap:.3f} "
            f"and CV std {cv_std:.3f}, suggesting possible overfitting. Check the split and repeat the evaluation."
        )
        recs = [
            "Increase regularization (lower max_depth, increase min_samples_leaf, adjust Ridge/Lasso alpha or C).",
            "Apply feature selection (SelectKBest / VarianceThreshold) to remove noisy or redundant features.",
            "Prefer ensemble bagging or conservative boosting learning rates over unconstrained single trees.",
        ]
        if lc_improving:
            recs.append("Validation learning curve is still trending upward with sample size—collecting more representative training rows should help.")
    else:
        diagnosis = "balanced_fit"
        explanation = (
            f"Training ({train_score:.3f}), validation ({val_score:.3f}), and CV ({cv_mean:.3f} ± {cv_std:.3f}) signals are well-aligned "
            f"with a controlled generalization gap ({gap:.3f})."
        )
        recs = [
            "Verify performance on the held-out test set and examine per-class recall or residual distributions.",
            "Compare multiple model families and check subgroup fairness before deployment.",
            "Monitor for dataset shift when scoring unseen production data.",
        ]
    return diagnosis, explanation, recs


def run_model_training_suite(
    df: pd.DataFrame,
    target_column: str,
    task_type: str = "auto",
    models: list[str] | None = None,
    imbalance_method: str | None = None,
    hyperparameter_tuning: bool = False,
    custom_hyperparams: dict[str, Any] | None = None,
    cv_folds: int = 5,
    test_size: float = 0.2,
    val_size: float = 0.2,
    random_state: int = 42,
    progress_cb: Callable[[int, str], None] | None = None,
    split_strategy: str = "random",
    split_column: str | None = None,
) -> dict[str, Any]:
    if target_column not in df.columns:
        raise ValueError(f"Target column '{target_column}' does not exist in dataset.")

    if len(df) > 100000 or df.size > 2_000_000:
        raise ValueError("Dataset exceeds model training budget.")
    data = df.dropna(subset=[target_column]).reset_index(drop=True)
    if len(data) < 30:
        raise ValueError(f"At least 30 non-null target rows are required for reliable train/val/test model training (found {len(data)}).")

    resolved_task = infer_task_type(data, target_column, task_type)
    X_all = data.drop(columns=[target_column])
    if X_all.shape[1] == 0:
        raise ValueError("No feature columns remain after removing the target column.")

    # Drop completely empty feature columns cleanly
    non_empty_cols = [c for c in X_all.columns if not X_all[c].isna().all()]
    if not non_empty_cols:
        raise ValueError("All feature columns are completely empty.")
    X_all = X_all[non_empty_cols]

    class_labels: list[str] = []
    if resolved_task == "classification":
        y_str = data[target_column].astype(str)
        counts = y_str.value_counts()
        if len(counts) < 2:
            raise ValueError("Classification requires at least two distinct target classes.")
        if int(counts.min()) < 3:
            raise ValueError(f"Smallest class '{counts.index[-1]}' has fewer than 3 samples; stratified train/val/test splitting requires >=3 samples per class.")
        le = LabelEncoder()
        y_all = le.fit_transform(y_str)
        class_labels = [str(c) for c in le.classes_]
        primary_metric_name = "f1_macro"
    else:
        y_num = pd.to_numeric(data[target_column], errors="coerce")
        valid_mask = y_num.notna()
        X_all = X_all.loc[valid_mask]
        y_all = y_num.loc[valid_mask].to_numpy(dtype=float)
        if len(y_all) < 30:
            raise ValueError("Insufficient numeric target rows for regression.")
        primary_metric_name = "r2"

    key = partition_key(X_all, split_strategy, split_column)
    if X_all.shape[1] == 0:
        raise ValueError("At least one independent predictor is required.")
    cv = Partitions(split_strategy, key, resolved_task == "classification", cv_folds, random_state)
    dev, test = cv.holdout(X_all, y_all, test_size)
    X_dev, X_test, y_dev, y_test = X_all.iloc[dev], X_all.iloc[test], y_all[dev], y_all[test]
    train, val = cv.holdout(X_dev, y_dev, val_size / (1.0 - test_size))
    X_train, X_val, y_train, y_val = X_dev.iloc[train], X_dev.iloc[val], y_dev[train], y_dev[val]
    if cv.classification and set(y_train) != set(y_all):
        raise ValueError("Training partition does not contain every class.")
    if min(len(train), len(val), len(test)) < 2:
        raise ValueError("Provide larger partitions to measure holdout performance.")

    if resolved_task == "classification":
        default_models = ["logistic_regression", "decision_tree", "random_forest", "gradient_boosting"]
        if _xgb_available():
            default_models.append("xgboost")
    else:
        default_models = [
            "linear_regression",
            "ridge",
            "lasso",
            "decision_tree_regressor",
            "random_forest_regressor",
            "gradient_boosting_regressor",
        ]

    requested_models = models if models else default_models
    effective_folds = cv.get_n_splits(X_dev, y_dev)

    split_info = {
        "total_rows": int(len(X_all)),
        "train_rows": int(len(X_train)),
        "validation_rows": int(len(X_val)),
        "test_rows": int(len(X_test)),
        "stratified": cv.classification and split_strategy == "random",
        "strategy": split_strategy,
        "test_fraction": test_size,
        "validation_fraction": val_size,
        "split_column": split_column if key is not None else None,
        "tuning_requested": hyperparameter_tuning,
        "learning_curve_scope": "base pipeline",
        "cv_folds": int(effective_folds),
        "feature_count": int(X_all.shape[1]),
        "class_labels": class_labels,
    }

    trained_results: list[dict[str, Any]] = []
    total_models = max(1, len(requested_models))

    for idx, model_key in enumerate(requested_models):
        if progress_cb:
            pct = 15 + int((idx / total_models) * 75)
            progress_cb(pct, f"Training and evaluating {model_key} ({idx + 1}/{total_models})")
        try:
            pipe, step_names = _build_pipeline(
                X_train,
                y_train,
                model_key,
                resolved_task,
                imbalance_method,
                custom_hyperparams or {},
                random_state,
            )

            tuned_params: dict[str, Any] = dict(custom_hyperparams or {})
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")

                evaluator = pipe
                if hyperparameter_tuning:
                    dists = _param_distributions(model_key)
                    if dists:
                        search = RandomizedSearchCV(
                            pipe,
                            param_distributions=dists,
                            n_iter=min(6, sum(len(v) for v in dists.values())),
                            cv=cv,
                            scoring=primary_metric_name,
                            random_state=random_state,
                            n_jobs=1,
                            error_score="raise",
                        )
                        evaluator = search
                        search.fit(X_train, y_train)
                        fitted_for_splits = search.best_estimator_
                        tuned_params.update({k.replace("model__", ""): v for k, v in search.best_params_.items()})
                    else:
                        fitted_for_splits = clone(pipe).fit(X_train, y_train)
                else:
                    fitted_for_splits = clone(pipe).fit(X_train, y_train)

                # Cross-validation across dev pool (strictly excludes held-out test set)
                cv_res = cross_validate(
                    clone(evaluator),
                    X_dev,
                    y_dev,
                    cv=cv,
                    scoring=primary_metric_name,
                    return_train_score=True,
                    n_jobs=1,
                )
                cv_scores = cv_res["test_score"]
                if not np.isfinite(cv_scores).all():
                    raise ValueError("Some validation folds could not be evaluated.")
                cv_mean = float(np.mean(cv_scores))
                cv_std = float(np.std(cv_scores))

                # Learning curve on dev pool
                train_sizes_abs, lc_train, lc_val = learning_curve(
                    clone(pipe),
                    X_dev,
                    y_dev,
                    cv=cv,
                    train_sizes=np.linspace(0.35, 1.0, 4),
                    scoring=primary_metric_name,
                    n_jobs=1,
                )
                lc_points = []
                for i in range(len(train_sizes_abs)):
                    tm = _clean_float(np.nanmean(lc_train[i]))
                    ts = _clean_float(np.nanstd(lc_train[i])) or 0.0
                    vm = _clean_float(np.nanmean(lc_val[i]))
                    vs = _clean_float(np.nanstd(lc_val[i])) or 0.0
                    if tm is not None and vm is not None:
                        lc_points.append(
                            {
                                "train_size": int(train_sizes_abs[i]),
                                "train_mean": tm,
                                "train_std": ts,
                                "val_mean": vm,
                                "val_std": vs,
                            }
                        )

                if resolved_task == "classification":
                    train_metrics, _ = _compute_classification_metrics(fitted_for_splits, X_train, y_train, class_labels, False)
                    val_metrics, _ = _compute_classification_metrics(fitted_for_splits, X_val, y_val, class_labels, False)
                    test_metrics, cm_data = _compute_classification_metrics(fitted_for_splits, X_test, y_test, class_labels, True)
                    train_primary = train_metrics["f1_macro"]
                    val_primary = val_metrics["f1_macro"]
                    test_primary = test_metrics["f1_macro"]
                else:
                    train_metrics = _compute_regression_metrics(fitted_for_splits, X_train, y_train)
                    val_metrics = _compute_regression_metrics(fitted_for_splits, X_val, y_val)
                    test_metrics = _compute_regression_metrics(fitted_for_splits, X_test, y_test)
                    cm_data = None
                    train_primary = train_metrics["r2"]
                    val_primary = val_metrics["r2"]
                    test_primary = test_metrics["r2"]

                feat_imp = _extract_feature_importance_and_shap(fitted_for_splits, X_val, resolved_task)
                diagnosis, explanation, recs = _diagnose_bias_variance(
                    resolved_task,
                    float(train_primary),
                    float(val_primary),
                    cv_mean,
                    cv_std,
                    lc_points,
                )

                trained_results.append(
                    {
                        "status": "completed",
                        "model_name": model_key,
                        "task_type": resolved_task,
                        "target_column": target_column,
                        "imbalance_method": imbalance_method or "none",
                        "hyperparameters": tuned_params,
                        "pipeline_steps": step_names,
                        "primary_metric_name": primary_metric_name,
                        "train_score": round(float(train_primary), 4),
                        "validation_score": round(float(val_primary), 4),
                        "test_score": round(float(test_primary), 4),
                        "cv_mean": round(cv_mean, 4),
                        "cv_std": round(cv_std, 4),
                        "generalization_gap": round(float(train_primary - val_primary), 4),
                        "diagnosis": diagnosis,
                        "diagnosis_explanation": explanation,
                        "train_metrics": train_metrics,
                        "validation_metrics": val_metrics,
                        "test_metrics": test_metrics,
                        "learning_curve": lc_points,
                        "confusion_matrix": cm_data,
                        "feature_importance": feat_imp,
                        "recommendations": recs,
                    }
                )
        except Exception as exc:
            trained_results.append(
                {
                    "status": "failed",
                    "model_name": model_key,
                    "task_type": resolved_task,
                    "error": "Training failed. Review class counts, model parameters and fold sizes.",
                }
            )

    completed = [r for r in trained_results if r["status"] == "completed"]
    best_model = max(completed, key=lambda r: r["validation_score"]) if completed else None
    return {
        "task_type": resolved_task,
        "target_column": target_column,
        "primary_metric_name": primary_metric_name,
        "split_info": split_info,
        "best_model_name": best_model["model_name"] if best_model else None,
        "models": trained_results,
    }
