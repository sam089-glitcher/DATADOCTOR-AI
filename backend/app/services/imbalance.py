from collections import Counter
from typing import Any
import warnings
from imblearn.over_sampling import ADASYN, RandomOverSampler, SMOTE, SMOTENC
from imblearn.pipeline import Pipeline as ImbPipeline
from imblearn.under_sampling import RandomUnderSampler
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import balanced_accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler


def _build_resampler(
    method: str,
    X_train: pd.DataFrame,
    y_train: pd.Series,
    numeric_cols: list[str],
    categorical_cols: list[str],
    random_state: int = 42,
):
    counts = Counter(y_train)
    min_count = min(counts.values()) if counts else 0

    if method == "class_weight":
        return None, "class_weight='balanced'"
    if method == "random_oversampling":
        return RandomOverSampler(random_state=random_state), "RandomOverSampler (training fold only)"
    if method == "random_undersampling":
        return RandomUnderSampler(random_state=random_state), "RandomUnderSampler (training fold only)"
    if method == "smote":
        if min_count < 2:
            raise ValueError("SMOTE requires at least 2 samples in the smallest class inside the training fold.")
        k_neighbors = min(5, min_count - 1)
        return SMOTE(random_state=random_state, k_neighbors=k_neighbors), f"SMOTE (k={k_neighbors}, training fold only)"
    if method == "smotenc":
        if not categorical_cols or not numeric_cols:
            if min_count < 2:
                raise ValueError("SMOTENC requires >=2 samples in smallest class.")
            k_neighbors = min(5, min_count - 1)
            return SMOTE(random_state=random_state, k_neighbors=k_neighbors), f"SMOTE fallback (k={k_neighbors}, no mixed numeric+categorical columns)"
        if min_count < 2:
            raise ValueError("SMOTENC requires >=2 samples in smallest class inside the training fold.")
        k_neighbors = min(5, min_count - 1)
        cat_indices = list(range(len(numeric_cols), len(numeric_cols) + len(categorical_cols)))
        return SMOTENC(categorical_features=cat_indices, random_state=random_state, k_neighbors=k_neighbors), f"SMOTENC (k={k_neighbors}, training fold only)"
    if method == "adasyn":
        if min_count < 3:
            raise ValueError("ADASYN requires at least 3 samples in the smallest class inside the training fold.")
        n_neighbors = min(5, min_count - 1)
        return ADASYN(random_state=random_state, n_neighbors=n_neighbors), f"ADASYN (n_neighbors={n_neighbors}, training fold only)"
    raise ValueError(f"Unsupported imbalance method: {method}")


def _evaluate_resampling_cv(
    df: pd.DataFrame,
    target: str,
    methods: list[str],
    random_state: int = 42,
) -> list[dict[str, Any]]:
    clean = df.dropna(subset=[target]).copy()
    y_raw = clean[target].astype(str)
    X = clean.drop(columns=[target])
    if X.shape[1] == 0 or len(clean) < 20:
        return []

    counts = y_raw.value_counts()
    min_class = int(counts.min())
    if len(counts) < 2 or min_class < 2:
        return []

    n_splits = min(5, min_class)
    if n_splits < 2:
        return []

    numeric_cols = X.select_dtypes(include=np.number).columns.tolist()
    categorical_cols = [c for c in X.columns if c not in numeric_cols]

    # Map classes cleanly to integers 0..K-1
    labels_sorted = sorted(counts.index.tolist())
    label_to_int = {lbl: idx for idx, lbl in enumerate(labels_sorted)}
    y_int = y_raw.map(label_to_int).to_numpy()

    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    results: list[dict[str, Any]] = []

    methods_to_eval = ["baseline"] + [m for m in methods if m != "baseline"]
    for method in methods_to_eval:
        fold_f1: list[float] = []
        fold_bal_acc: list[float] = []
        fold_prec: list[float] = []
        fold_rec: list[float] = []
        train_before_counts: Counter = Counter()
        train_after_counts: Counter = Counter()
        val_counts: Counter = Counter()
        error_msg = None

        try:
            for fold_idx, (train_idx, val_idx) in enumerate(skf.split(X, y_int)):
                X_tr, X_va = X.iloc[train_idx], X.iloc[val_idx]
                y_tr, y_va = y_int[train_idx], y_int[val_idx]

                if fold_idx == 0:
                    train_before_counts = Counter(labels_sorted[int(v)] for v in y_tr)
                    val_counts = Counter(labels_sorted[int(v)] for v in y_va)

                if method == "smotenc" and categorical_cols and numeric_cols:
                    # Impute first, ordinal-encode categoricals for SMOTENC, resample ONLY X_tr/y_tr, then train
                    pre_num = SimpleImputer(strategy="median")
                    pre_cat = ImbPipeline([
                        ("imp", SimpleImputer(strategy="most_frequent")),
                        ("ord", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)),
                    ])
                    pre = ColumnTransformer(
                        [("num", pre_num, numeric_cols), ("cat", pre_cat, categorical_cols)],
                        remainder="drop",
                    )
                    X_tr_enc = pre.fit_transform(X_tr)
                    X_va_enc = pre.transform(X_va)
                    sampler, _ = _build_resampler(method, X_tr, pd.Series(y_tr), numeric_cols, categorical_cols, random_state)
                    X_tr_res, y_tr_res = sampler.fit_resample(X_tr_enc, y_tr)
                    if fold_idx == 0:
                        train_after_counts = Counter(labels_sorted[int(v)] for v in y_tr_res)
                    clf = RandomForestClassifier(n_estimators=80, min_samples_leaf=2, random_state=random_state, n_jobs=1)
                    clf.fit(X_tr_res, y_tr_res)
                    preds = clf.predict(X_va_enc)
                else:
                    transformers = []
                    if numeric_cols:
                        transformers.append(
                            ("num", ImbPipeline([("imp", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric_cols)
                        )
                    if categorical_cols:
                        transformers.append(
                            ("cat", ImbPipeline([("imp", SimpleImputer(strategy="most_frequent")), ("ohe", OneHotEncoder(handle_unknown="ignore", max_categories=50, sparse_output=False))]), categorical_cols)
                        )
                    pre = ColumnTransformer(transformers, remainder="drop")
                    X_tr_enc = pre.fit_transform(X_tr)
                    X_va_enc = pre.transform(X_va)

                    if method == "baseline":
                        X_tr_res, y_tr_res = X_tr_enc, y_tr
                        clf = RandomForestClassifier(n_estimators=80, min_samples_leaf=2, random_state=random_state, n_jobs=1)
                    elif method == "class_weight":
                        X_tr_res, y_tr_res = X_tr_enc, y_tr
                        clf = RandomForestClassifier(n_estimators=80, min_samples_leaf=2, class_weight="balanced", random_state=random_state, n_jobs=1)
                    else:
                        sampler, _ = _build_resampler(method, X_tr, pd.Series(y_tr), numeric_cols, categorical_cols, random_state)
                        X_tr_res, y_tr_res = sampler.fit_resample(X_tr_enc, y_tr)
                        clf = RandomForestClassifier(n_estimators=80, min_samples_leaf=2, random_state=random_state, n_jobs=1)

                    if fold_idx == 0:
                        train_after_counts = Counter(labels_sorted[int(v)] for v in y_tr_res)

                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        clf.fit(X_tr_res, y_tr_res)
                    preds = clf.predict(X_va_enc)

                fold_f1.append(float(f1_score(y_va, preds, average="macro", zero_division=0)))
                fold_bal_acc.append(float(balanced_accuracy_score(y_va, preds)))
                fold_prec.append(float(precision_score(y_va, preds, average="macro", zero_division=0)))
                fold_rec.append(float(recall_score(y_va, preds, average="macro", zero_division=0)))
        except Exception as exc:
            error_msg = str(exc)[:200]

        if error_msg:
            results.append({"method": method, "status": "unavailable", "reason": error_msg})
        else:
            results.append(
                {
                    "method": method,
                    "status": "completed",
                    "cv_folds": n_splits,
                    "macro_f1": round(float(np.mean(fold_f1)), 4),
                    "macro_f1_std": round(float(np.std(fold_f1)), 4),
                    "balanced_accuracy": round(float(np.mean(fold_bal_acc)), 4),
                    "macro_precision": round(float(np.mean(fold_prec)), 4),
                    "macro_recall": round(float(np.mean(fold_rec)), 4),
                    "fold1_train_before": {str(k): int(train_before_counts.get(k, 0)) for k in labels_sorted},
                    "fold1_train_after": {str(k): int(train_after_counts.get(k, 0)) for k in labels_sorted},
                    "fold1_validation_untouched": {str(k): int(val_counts.get(k, 0)) for k in labels_sorted},
                }
            )
    return results


def analyze_imbalance(
    df: pd.DataFrame,
    target: str | None,
    compare_resampling: bool = False,
    resampling_methods: list[str] | None = None,
) -> dict[str, Any] | None:
    if not target:
        return None
    if target not in df.columns:
        return {"status": "error", "error": f"Target column '{target}' was not found."}

    y_raw = df[target].dropna()
    if y_raw.empty:
        return {"status": "error", "error": "Target column contains no non-missing values."}

    # Guard against continuous regression targets mistaken for classification
    nunique = int(y_raw.nunique())
    if pd.api.types.is_float_dtype(y_raw) and nunique > 20 and (y_raw % 1 != 0).any():
        return {
            "status": "not_applicable",
            "classification_type": "continuous_numeric",
            "message": f"Target column '{target}' appears continuous ({nunique} distinct numeric values). Class imbalance applies to classification targets.",
        }

    counts = y_raw.astype(str).value_counts()
    total = int(counts.sum())
    num_classes = int(len(counts))

    if num_classes < 2:
        return {
            "status": "not_applicable",
            "classification_type": "single_class",
            "is_imbalanced": False,
            "ratio": 1.0,
            "severity": "none",
            "classes": [{"label": str(k), "count": int(v), "percentage": 100.0, "is_rare": False} for k, v in counts.items()],
            "recommendations": ["Only one target class is present; supervised classification requires at least two classes."],
        }

    classification_type = "binary" if num_classes == 2 else "multiclass"
    majority_label = str(counts.index[0])
    minority_label = str(counts.index[-1])
    majority_count = int(counts.iloc[0])
    minority_count = int(counts.iloc[-1])
    ratio = round(float(majority_count / max(minority_count, 1)), 2)

    if ratio < 1.5:
        severity = "balanced"
    elif ratio < 3.0:
        severity = "mild"
    elif ratio < 10.0:
        severity = "moderate"
    else:
        severity = "severe"

    is_imbalanced = ratio >= 1.5
    rare_classes = []
    classes = []
    for k, v in counts.items():
        pct = round(float(v / total * 100), 2)
        is_rare = pct < 5.0 or int(v) < 10
        if is_rare:
            rare_classes.append(str(k))
        classes.append(
            {
                "label": str(k),
                "count": int(v),
                "percentage": pct,
                "is_minority": str(k) == minority_label,
                "is_majority": str(k) == majority_label,
                "is_rare": is_rare,
            }
        )

    feature_df = df.drop(columns=[target])
    has_categorical = bool(feature_df.select_dtypes(exclude=np.number).shape[1] > 0)
    has_numeric = bool(feature_df.select_dtypes(include=np.number).shape[1] > 0)

    recommended_methods = []
    if is_imbalanced:
        recommended_methods.append("class_weight")
        if minority_count >= 6:
            if has_categorical and has_numeric:
                recommended_methods.append("smotenc")
            elif has_numeric:
                recommended_methods.append("smote")
            recommended_methods.append("adasyn")
        recommended_methods.append("random_oversampling")
        if minority_count >= 50 and total >= 500:
            recommended_methods.append("random_undersampling")
    else:
        recommended_methods.append("class_weight")

    recommendations = []
    if is_imbalanced:
        recommendations.append(f"Imbalance severity is {severity} ({ratio}:1 majority-to-minority ratio). Do not rely on raw accuracy; prioritize macro-F1, balanced accuracy, and PR-AUC.")
        recommendations.append("Always use stratified train/validation/test splits and apply any oversampling/undersampling strictly inside training folds—never on validation or test splits.")
        recommendations.append("Start with class_weight='balanced' before synthetic resampling so original feature distributions remain unaltered.")
        if minority_count < 6:
            recommendations.append(f"Smallest class '{minority_label}' has only {minority_count} rows; nearest-neighbor methods (SMOTE/ADASYN) are unsuitable or constrained—prefer class weights or collect more minority samples.")
        elif has_categorical and has_numeric:
            recommendations.append("Dataset contains mixed numeric and categorical features; prefer SMOTENC over plain numeric SMOTE when synthetic oversampling is tested.")
    else:
        recommendations.append("Class distribution does not exceed the 1.5:1 imbalance threshold. Use stratified splits and inspect per-class recall anyway.")

    comparison = []
    if compare_resampling:
        methods = resampling_methods or ["class_weight", "random_oversampling", "random_undersampling", "smotenc" if has_categorical else "smote"]
        comparison = _evaluate_resampling_cv(df, target, methods)

    return {
        "status": "completed",
        "target_column": target,
        "classification_type": classification_type,
        "total_labeled_rows": total,
        "num_classes": num_classes,
        "is_imbalanced": is_imbalanced,
        "severity": severity,
        "ratio": ratio,
        "majority_class": {"label": majority_label, "count": majority_count, "percentage": classes[0]["percentage"]},
        "minority_class": {"label": minority_label, "count": minority_count, "percentage": classes[-1]["percentage"]},
        "rare_classes": rare_classes,
        "classes": classes,
        "supported_methods": [
            {"id": "class_weight", "name": "Class Weights (balanced)", "recommended": "class_weight" in recommended_methods, "note": "Reweights loss function without synthesizing samples."},
            {"id": "random_oversampling", "name": "Random Oversampling", "recommended": "random_oversampling" in recommended_methods, "note": "Duplicates minority training rows inside CV folds; may increase overfitting risk."},
            {"id": "random_undersampling", "name": "Random Undersampling", "recommended": "random_undersampling" in recommended_methods, "note": "Subsamples majority training rows; discards information on smaller datasets."},
            {"id": "smote", "name": "SMOTE", "recommended": "smote" in recommended_methods, "note": "Synthesizes minority samples via k-NN interpolation on encoded features inside training folds."},
            {"id": "smotenc", "name": "SMOTENC", "recommended": "smotenc" in recommended_methods, "note": "Mixed numeric + categorical synthetic oversampling inside training folds."},
            {"id": "adasyn", "name": "ADASYN", "recommended": "adasyn" in recommended_methods, "note": "Focuses synthetic samples near harder minority boundaries inside training folds."},
        ],
        "recommended_methods": recommended_methods,
        "recommendations": recommendations,
        "resampling_comparison": comparison,
        "methodology_note": "Resampling transforms ONLY training folds during cross-validation; validation and test sets remain strictly unmodified to prevent data leakage.",
    }
