from typing import Any
import warnings
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def _safe_float(val: Any, digits: int = 4) -> float | None:
    try:
        if val is None or pd.isna(val):
            return None
        f = float(val)
        if not np.isfinite(f):
            return None
        return round(f, digits)
    except Exception:
        return None


def _analyze_representation_and_sampling(df: pd.DataFrame, sensitive: str) -> tuple[dict[str, Any], dict[str, Any]]:
    total_rows = len(df)
    missing_group = int(df[sensitive].isna().sum())
    valid = df[sensitive].dropna().astype(str)
    counts = valid.value_counts()
    n_groups = len(counts)
    expected_uniform_pct = (100.0 / n_groups) if n_groups else 0.0

    groups_info = []
    underrepresented = []
    small_sample_groups = []
    for grp, cnt in counts.items():
        pct = round(float(cnt / max(len(valid), 1) * 100), 2)
        is_underrep = n_groups >= 2 and (pct < max(10.0, expected_uniform_pct * 0.5))
        is_small = int(cnt) < 20
        if is_underrep:
            underrepresented.append(str(grp))
        if is_small:
            small_sample_groups.append(str(grp))
        groups_info.append(
            {
                "group": str(grp),
                "count": int(cnt),
                "percentage": pct,
                "underrepresented": is_underrep,
                "small_sample": is_small,
            }
        )

    rep_ratio = round(float(counts.max() / max(counts.min(), 1)), 2) if n_groups >= 2 else 1.0

    representation = {
        "sensitive_column": sensitive,
        "total_rows": total_rows,
        "valid_group_rows": int(len(valid)),
        "missing_group_rows": missing_group,
        "missing_group_pct": round(float(missing_group / max(total_rows, 1) * 100), 2),
        "num_groups": n_groups,
        "representation_ratio": rep_ratio,
        "groups": groups_info,
        "underrepresented_groups": underrepresented,
        "small_sample_groups": small_sample_groups,
    }

    sampling_signals = []
    if rep_ratio >= 3.0:
        sampling_signals.append(f"Uneven group representation detected (largest-to-smallest ratio {rep_ratio}:1).")
    if missing_group > 0:
        sampling_signals.append(f"{missing_group} rows ({representation['missing_group_pct']}%) are missing '{sensitive}' values, which may indicate non-random missingness.")
    if small_sample_groups:
        sampling_signals.append(f"Small sample sizes (<20 rows) in group(s): {', '.join(small_sample_groups)}. Estimates for small subgroups have wide uncertainty.")
    if not sampling_signals:
        sampling_signals.append("No severe group imbalance detected within the observed dataset.")

    sampling = {
        "potential_sampling_issues": len(underrepresented) > 0 or rep_ratio >= 3.0 or missing_group > 0,
        "signals": sampling_signals,
        "caveat": (
            "Dataset-internal group frequencies cannot prove or disprove population representativeness on their own. "
            "Compare these proportions against verified external reference population benchmarks before concluding sampling bias."
        ),
    }
    return representation, sampling


def _analyze_measurement_bias(df: pd.DataFrame, sensitive: str, target: str | None) -> dict[str, Any]:
    valid = df.dropna(subset=[sensitive]).copy()
    valid[sensitive] = valid[sensitive].astype(str)
    groups = valid[sensitive].value_counts().index.tolist()
    if len(groups) < 2:
        return {"status": "not_applicable", "message": "At least two groups are required for measurement comparison."}

    feature_cols = [c for c in valid.columns if c not in {sensitive, target}]
    missingness_disparities = []
    for col in feature_cols[:40]:
        per_group_miss = {}
        for grp in groups:
            sub = valid[valid[sensitive] == grp]
            per_group_miss[grp] = round(float(sub[col].isna().mean() * 100), 2)
        vals = list(per_group_miss.values())
        gap = round(max(vals) - min(vals), 2) if vals else 0.0
        if gap >= 5.0:
            missingness_disparities.append(
                {"feature": str(col), "missing_pct_by_group": per_group_miss, "max_gap_pct": gap}
            )
    missingness_disparities.sort(key=lambda x: x["max_gap_pct"], reverse=True)

    numeric_cols = [c for c in feature_cols if pd.api.types.is_numeric_dtype(valid[c]) and not pd.api.types.is_bool_dtype(valid[c])][:15]
    distribution_shifts = []
    for col in numeric_cols:
        overall_std = float(valid[col].dropna().std()) if valid[col].dropna().shape[0] > 1 else 0.0
        per_group_stats = {}
        means = []
        for grp in groups:
            s = valid.loc[valid[sensitive] == grp, col].dropna()
            if len(s) >= 2:
                m = float(s.mean())
                means.append(m)
                per_group_stats[grp] = {
                    "mean": _safe_float(m, 3),
                    "median": _safe_float(s.median(), 3),
                    "n": int(len(s)),
                }
        if len(means) >= 2 and overall_std > 0:
            smd = round(float((max(means) - min(means)) / overall_std), 3)
            if smd >= 0.4:
                distribution_shifts.append(
                    {
                        "feature": str(col),
                        "standardized_mean_diff": smd,
                        "group_stats": per_group_stats,
                    }
                )
    distribution_shifts.sort(key=lambda x: x["standardized_mean_diff"], reverse=True)

    return {
        "status": "completed",
        "missingness_disparities": missingness_disparities[:15],
        "feature_distribution_shifts": distribution_shifts[:12],
        "interpretation": (
            "Large missingness gaps or feature distribution shifts across groups can indicate differential measurement, recording coverage, or underlying structural differences. "
            "Inspect upstream data collection pipelines before assuming model bias alone."
        ),
    }


def _analyze_label_bias(df: pd.DataFrame, sensitive: str, target: str | None) -> dict[str, Any]:
    if not target or target not in df.columns:
        return {
            "status": "not_available",
            "message": "Select a target column to examine group-level label distributions.",
        }
    valid = df.dropna(subset=[sensitive, target]).copy()
    if len(valid) < 10 or valid[sensitive].nunique() < 2:
        return {"status": "not_available", "message": "Insufficient labeled samples across at least two groups."}

    valid[sensitive] = valid[sensitive].astype(str)
    if pd.api.types.is_float_dtype(valid[target]) and valid[target].nunique() > 20:
        # Numeric regression target summary by group
        summary = {}
        for grp, grp_df in valid.groupby(sensitive):
            summary[str(grp)] = {
                "count": int(len(grp_df)),
                "mean": _safe_float(grp_df[target].mean(), 4),
                "median": _safe_float(grp_df[target].median(), 4),
                "std": _safe_float(grp_df[target].std(), 4),
            }
        return {
            "status": "completed",
            "target_kind": "continuous",
            "group_target_summary": summary,
            "caution": "Group target averages reflect observed outcomes only; do not infer systematic label bias without domain validation and confounding controls.",
        }

    ct = pd.crosstab(valid[sensitive], valid[target].astype(str))
    rates_by_group = {}
    for grp in ct.index:
        row_sum = int(ct.loc[grp].sum())
        rates_by_group[str(grp)] = {
            "total": row_sum,
            "distribution": {str(lbl): round(float(ct.loc[grp, lbl] / max(row_sum, 1) * 100), 2) for lbl in ct.columns},
        }

    p_val = None
    flagged_disparity = False
    try:
        if ct.shape[0] >= 2 and ct.shape[1] >= 2:
            _, p_val_raw, _, _ = chi2_contingency(ct)
            p_val = _safe_float(p_val_raw, 5)
            # Check magnitude of max rate difference across groups for primary class
            first_col = ct.columns[0]
            props = [float(ct.loc[g, first_col] / max(ct.loc[g].sum(), 1)) for g in ct.index]
            if (max(props) - min(props)) >= 0.10 and (p_val_raw < 0.05):
                flagged_disparity = True
    except Exception:
        pass

    return {
        "status": "completed",
        "target_kind": "categorical",
        "contingency_p_value": p_val,
        "flagged_outcome_disparity": flagged_disparity,
        "group_label_distributions": rates_by_group,
        "caution": (
            "Observed group-level label differences do NOT prove systematic label bias or unfair human annotation. "
            "Disparities may arise from legitimate base-rate differences, unmeasured confounders, or historical collection bias. Validate labels with domain experts."
        ),
    }


def analyze_fairness(
    df: pd.DataFrame,
    target: str | None,
    sensitive: str | None,
    positive_label: str | None = None,
    experiment_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not sensitive or sensitive not in df.columns:
        return {"status": "error", "message": "A valid sensitive column must be selected."}

    representation, sampling = _analyze_representation_and_sampling(df, sensitive)
    measurement = _analyze_measurement_bias(df, sensitive, target)
    label_bias = _analyze_label_bias(df, sensitive, target)

    model_fairness: dict[str, Any]
    if not target or target not in df.columns:
        model_fairness = {
            "status": "not_available",
            "message": "Select a target column (and train/evaluate a binary classifier) to calculate Fairlearn prediction fairness metrics.",
        }
    else:
        data = df.dropna(subset=[target, sensitive]).copy()
        if data[sensitive].nunique() < 2:
            model_fairness = {"status": "not_available", "message": "The sensitive column has fewer than two groups."}
        elif data[target].nunique() != 2:
            model_fairness = {
                "status": "not_available",
                "message": "Model-level Fairlearn parity/odds metrics currently require a binary classification target (2 classes).",
            }
        elif len(data) < 40 or data[target].value_counts().min() < 4:
            model_fairness = {
                "status": "not_available",
                "message": "At least 40 labeled rows and >=4 samples per target class are required for a held-out fairness evaluation.",
            }
        else:
            try:
                from fairlearn.metrics import (
                    MetricFrame,
                    demographic_parity_difference,
                    demographic_parity_ratio,
                    equalized_odds_difference,
                    false_positive_rate,
                    false_positive_rate_difference,
                    selection_rate,
                    true_positive_rate,
                    true_positive_rate_difference,
                )

                y_str = data[target].astype(str)
                labels = y_str.value_counts().index.tolist()
                chosen_pos = str(positive_label) if positive_label and str(positive_label) in labels else str(labels[0])
                y_bin = (y_str == chosen_pos).astype(int)
                groups = data[sensitive].astype(str)

                X = data.drop(columns=[target, sensitive])
                if X.shape[1] == 0:
                    model_fairness = {
                        "status": "not_available",
                        "message": "At least one non-sensitive feature column is required to evaluate model predictions.",
                    }
                else:
                    numeric = X.select_dtypes(include=np.number).columns.tolist()
                    categorical = [c for c in X.columns if c not in numeric]
                    transformers = []
                    if numeric:
                        transformers.append(
                            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric)
                        )
                    if categorical:
                        transformers.append(
                            ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")), ("ohe", OneHotEncoder(handle_unknown="ignore", max_categories=100))]), categorical)
                        )
                    pre = ColumnTransformer(transformers, remainder="drop")
                    clf = Pipeline(
                        [
                            ("preprocess", pre),
                            (
                                "model",
                                RandomForestClassifier(
                                    n_estimators=100,
                                    min_samples_leaf=2,
                                    class_weight="balanced",
                                    random_state=42,
                                    n_jobs=1,
                                ),
                            ),
                        ]
                    )

                    X_train, X_test, y_train, y_test, g_train, g_test = train_test_split(
                        X, y_bin, groups, test_size=0.25, random_state=42, stratify=y_bin
                    )
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        clf.fit(X_train, y_train)
                        preds = clf.predict(X_test)

                    def _count_fn(yt, yp):
                        return len(yt)

                    def _acc_fn(yt, yp):
                        return accuracy_score(yt, yp)

                    def _prec_fn(yt, yp):
                        return precision_score(yt, yp, zero_division=0)

                    def _rec_fn(yt, yp):
                        return recall_score(yt, yp, zero_division=0)

                    frame = MetricFrame(
                        metrics={
                            "selection_rate": selection_rate,
                            "true_positive_rate": true_positive_rate,
                            "false_positive_rate": false_positive_rate,
                            "accuracy": _acc_fn,
                            "precision": _prec_fn,
                            "recall": _rec_fn,
                            "test_count": _count_fn,
                        },
                        y_true=y_test,
                        y_pred=preds,
                        sensitive_features=g_test,
                    )

                    dpd = _safe_float(demographic_parity_difference(y_true=y_test, y_pred=preds, sensitive_features=g_test))
                    dpr = _safe_float(demographic_parity_ratio(y_true=y_test, y_pred=preds, sensitive_features=g_test))
                    eod = _safe_float(equalized_odds_difference(y_true=y_test, y_pred=preds, sensitive_features=g_test))
                    tprd = _safe_float(true_positive_rate_difference(y_true=y_test, y_pred=preds, sensitive_features=g_test))
                    fprd = _safe_float(false_positive_rate_difference(y_true=y_test, y_pred=preds, sensitive_features=g_test))

                    by_group_records = []
                    small_test_warnings = []
                    for grp in frame.by_group.index:
                        row_m = frame.by_group.loc[grp]
                        cnt = int(row_m["test_count"])
                        if cnt < 15:
                            small_test_warnings.append(f"Group '{grp}' only has {cnt} test samples; group rates have high variance.")
                        by_group_records.append(
                            {
                                "group": str(grp),
                                "test_count": cnt,
                                "selection_rate": _safe_float(row_m["selection_rate"]),
                                "true_positive_rate": _safe_float(row_m["true_positive_rate"]),
                                "false_positive_rate": _safe_float(row_m["false_positive_rate"]),
                                "accuracy": _safe_float(row_m["accuracy"]),
                                "precision": _safe_float(row_m["precision"]),
                                "recall": _safe_float(row_m["recall"]),
                                "small_sample_warning": cnt < 15,
                            }
                        )

                    model_fairness = {
                        "status": "completed",
                        "evaluation_model": (experiment_info or {}).get("model_name", "Held-out RandomForestClassifier (sensitive column excluded from features)"),
                        "sensitive_column": sensitive,
                        "positive_label_used": chosen_pos,
                        "test_sample_count": int(len(y_test)),
                        "demographic_parity_difference": dpd,
                        "demographic_parity_ratio": dpr,
                        "equalized_odds_difference": eod,
                        "true_positive_rate_difference": tprd,
                        "false_positive_rate_difference": fprd,
                        "group_selection_rates": {r["group"]: r["selection_rate"] for r in by_group_records},
                        "by_group": by_group_records,
                        "small_sample_warnings": small_test_warnings,
                        "limitations": [
                            "Sensitive attribute was excluded from training features, though correlated proxy features can still produce group disparities.",
                            "Demographic parity and equalized odds cannot always be satisfied simultaneously when base rates differ across groups.",
                            "Thresholds (such as 0.1 difference or 0.8 ratio) are contextual screening heuristics, not universal legal or ethical rules.",
                            "Subgroup metrics on small test counts are statistically noisy and require confidence intervals or larger samples.",
                        ],
                    }
            except ImportError:
                model_fairness = {"status": "unavailable", "message": "Install fairlearn to enable model-level fairness metrics."}
            except Exception as exc:
                model_fairness = {"status": "error", "message": "The holdout model could not be evaluated. Check class counts and group coverage."}

    recommendations = []
    if representation["underrepresented_groups"]:
        recommendations.append(
            f"Underrepresented group(s) detected ({', '.join(representation['underrepresented_groups'])}). "
            "Collect additional samples where possible and report stratified metrics per subgroup rather than aggregate accuracy alone."
        )
    if measurement.get("missingness_disparities"):
        top_miss = measurement["missingness_disparities"][0]
        recommendations.append(
            f"Feature '{top_miss['feature']}' exhibits a {top_miss['max_gap_pct']}% missingness gap across groups. "
            "Add missingness indicators and investigate collection differences."
        )
    if model_fairness.get("status") == "completed":
        dpd = model_fairness.get("demographic_parity_difference") or 0.0
        eod = model_fairness.get("equalized_odds_difference") or 0.0
        if dpd > 0.1 or eod > 0.1:
            recommendations.append(
                f"Model predictions show screening disparity (DPD={dpd}, EOD={eod}). "
                "Evaluate threshold calibration per context, check proxy features, and test Fairlearn mitigation constraints if legally and ethically appropriate."
            )
        else:
            recommendations.append("Observed screening parity/odds differences are below 0.1 on the held-out split; continue monitoring subgroup error rates and small-sample variance.")
    if not recommendations:
        recommendations.append("Review representation, label semantics, and external population benchmarks with domain stakeholders.")

    return {
        "status": "completed",
        "sensitive_column": sensitive,
        "target_column": target,
        "separation_notice": "Statistical and fairness bias metrics are computed separately from ML model bias/variance (underfitting/overfitting) diagnostics.",
        "representation_bias": representation,
        "sampling_bias": sampling,
        "label_bias": label_bias,
        "measurement_bias": measurement,
        "model_fairness": model_fairness,
        "recommendations": recommendations,
    }
