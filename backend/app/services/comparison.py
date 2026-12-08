from typing import Any
import pandas as pd
from app.services.imbalance import analyze_imbalance
from app.services.profiling import profile_dataset


def _diff(before_val: float | int | None, after_val: float | int | None, digits: int = 4) -> float | None:
    if before_val is None or after_val is None:
        return None
    return round(float(after_val) - float(before_val), digits)


def build_before_after_comparison(
    original_df: pd.DataFrame,
    optimized_df: pd.DataFrame,
    target_column: str | None,
    baseline_experiments: list[dict[str, Any]],
    optimized_experiments: list[dict[str, Any]],
    fairness_history: list[dict[str, Any]],
    original_version_meta: dict[str, Any],
    optimized_version_meta: dict[str, Any],
) -> dict[str, Any]:
    orig_prof = profile_dataset(original_df)
    opt_prof = profile_dataset(optimized_df)

    orig_outliers = sum(o["iqr_outliers"] for o in orig_prof["outliers"])
    opt_outliers = sum(o["iqr_outliers"] for o in opt_prof["outliers"])

    dataset_comparison = {
        "original_version": original_version_meta,
        "optimized_version": optimized_version_meta,
        "is_same_version": original_version_meta.get("id") == optimized_version_meta.get("id"),
        "metrics": [
            {
                "metric": "Health Score",
                "before": orig_prof["quality_score"],
                "after": opt_prof["quality_score"],
                "delta": _diff(orig_prof["quality_score"], opt_prof["quality_score"], 1),
                "higher_is_better": True,
            },
            {
                "metric": "Missing Value %",
                "before": orig_prof["missing_pct"],
                "after": opt_prof["missing_pct"],
                "delta": _diff(orig_prof["missing_pct"], opt_prof["missing_pct"], 2),
                "higher_is_better": False,
            },
            {
                "metric": "Duplicate Rows",
                "before": orig_prof["duplicate_rows"],
                "after": opt_prof["duplicate_rows"],
                "delta": _diff(orig_prof["duplicate_rows"], opt_prof["duplicate_rows"], 0),
                "higher_is_better": False,
            },
            {
                "metric": "IQR Outlier Instances",
                "before": orig_outliers,
                "after": opt_outliers,
                "delta": _diff(orig_outliers, opt_outliers, 0),
                "higher_is_better": False,
            },
            {
                "metric": "Row Count",
                "before": orig_prof["rows"],
                "after": opt_prof["rows"],
                "delta": _diff(orig_prof["rows"], opt_prof["rows"], 0),
                "higher_is_better": None,
            },
            {
                "metric": "Feature / Column Count",
                "before": orig_prof["columns_count"],
                "after": opt_prof["columns_count"],
                "delta": _diff(orig_prof["columns_count"], opt_prof["columns_count"], 0),
                "higher_is_better": None,
            },
        ],
    }

    class_distribution_comparison = None
    if target_column and target_column in original_df.columns and target_column in optimized_df.columns:
        orig_imb = analyze_imbalance(original_df, target_column)
        opt_imb = analyze_imbalance(optimized_df, target_column)
        if orig_imb and orig_imb.get("classes") and opt_imb and opt_imb.get("classes"):
            class_distribution_comparison = {
                "target_column": target_column,
                "before": orig_imb["classes"],
                "after": opt_imb["classes"],
                "before_ratio": orig_imb["ratio"],
                "after_ratio": opt_imb["ratio"],
            }

    # Best baseline vs best optimized model
    best_base = max(baseline_experiments, key=lambda e: e.get("validation_score") or -9999) if baseline_experiments else None
    best_opt = max(optimized_experiments, key=lambda e: e.get("validation_score") or -9999) if optimized_experiments else None

    tradeoffs: list[str] = []
    warnings: list[str] = []
    model_metric_rows: list[dict[str, Any]] = []

    if best_base and best_opt:
        task_type = best_base.get("task_type", "classification")
        b_val = best_base.get("validation_metrics", {})
        o_val = best_opt.get("validation_metrics", {})
        b_test = best_base.get("test_metrics", {})
        o_test = best_opt.get("test_metrics", {})

        if task_type == "classification":
            keys = [
                ("Validation Macro-F1", b_val.get("f1_macro"), o_val.get("f1_macro"), True),
                ("Test Macro-F1", b_test.get("f1_macro"), o_test.get("f1_macro"), True),
                ("Validation Precision (Macro)", b_val.get("precision_macro"), o_val.get("precision_macro"), True),
                ("Validation Recall (Macro)", b_val.get("recall_macro"), o_val.get("recall_macro"), True),
                ("Validation Balanced Accuracy", b_val.get("balanced_accuracy"), o_val.get("balanced_accuracy"), True),
                ("Test Accuracy", b_test.get("accuracy"), o_test.get("accuracy"), True),
                ("Test ROC-AUC", b_test.get("roc_auc"), o_test.get("roc_auc"), True),
                ("Test PR-AUC", b_test.get("pr_auc"), o_test.get("pr_auc"), True),
                ("CV Mean", best_base.get("cv_mean"), best_opt.get("cv_mean"), True),
                ("CV Variability (Std)", best_base.get("cv_std"), best_opt.get("cv_std"), False),
                ("Generalization Gap", best_base.get("generalization_gap"), best_opt.get("generalization_gap"), False),
            ]
        else:
            keys = [
                ("Validation R²", b_val.get("r2"), o_val.get("r2"), True),
                ("Test R²", b_test.get("r2"), o_test.get("r2"), True),
                ("Validation RMSE", b_val.get("rmse"), o_val.get("rmse"), False),
                ("Test RMSE", b_test.get("rmse"), o_test.get("rmse"), False),
                ("Validation MAE", b_val.get("mae"), o_val.get("mae"), False),
                ("Test MAE", b_test.get("mae"), o_test.get("mae"), False),
                ("CV Mean", best_base.get("cv_mean"), best_opt.get("cv_mean"), True),
                ("CV Variability (Std)", best_base.get("cv_std"), best_opt.get("cv_std"), False),
                ("Generalization Gap", best_base.get("generalization_gap"), best_opt.get("generalization_gap"), False),
            ]

        for label, b_v, o_v, hib in keys:
            if b_v is not None or o_v is not None:
                model_metric_rows.append(
                    {
                        "metric": label,
                        "before": b_v,
                        "after": o_v,
                        "delta": _diff(b_v, o_v, 4),
                        "higher_is_better": hib,
                    }
                )

        # Honest trade-off detection
        if task_type == "classification":
            prec_d = _diff(b_val.get("precision_macro"), o_val.get("precision_macro"))
            rec_d = _diff(b_val.get("recall_macro"), o_val.get("recall_macro"))
            f1_d = _diff(b_val.get("f1_macro"), o_val.get("f1_macro"))
            acc_d = _diff(b_test.get("accuracy"), o_test.get("accuracy"))
            if prec_d is not None and rec_d is not None and ((prec_d > 0.01 and rec_d < -0.01) or (rec_d > 0.01 and prec_d < -0.01)):
                tradeoffs.append(
                    f"Precision-Recall trade-off observed: precision changed by {prec_d:+.4f} while recall changed by {rec_d:+.4f}."
                )
            if f1_d is not None and acc_d is not None and f1_d > 0.01 and acc_d < -0.005:
                tradeoffs.append(
                    f"Minority-class Macro-F1 improved ({f1_d:+.4f}) while overall raw accuracy slightly decreased ({acc_d:+.4f}), which is common when prioritizing imbalanced class recall."
                )
            if f1_d is not None and f1_d <= 0:
                warnings.append(
                    f"Optimized model validation Macro-F1 did not exceed baseline ({f1_d:+.4f}). Retain the baseline or review transformations."
                )
        else:
            r2_d = _diff(b_val.get("r2"), o_val.get("r2"))
            rmse_d = _diff(b_val.get("rmse"), o_val.get("rmse"))
            if r2_d is not None and r2_d <= 0:
                warnings.append(f"Optimized regression R² did not improve over baseline ({r2_d:+.4f}).")
            if rmse_d is not None and rmse_d > 0:
                warnings.append(f"Validation RMSE increased by {rmse_d:+.4f}; review outlier capping or feature scaling choices.")

        cv_std_d = _diff(best_base.get("cv_std"), best_opt.get("cv_std"))
        if cv_std_d is not None and cv_std_d > 0.02:
            tradeoffs.append(f"Cross-validation variability (std) increased by {cv_std_d:+.4f} after optimization.")
    elif not best_base:
        warnings.append("No baseline model experiment has been trained yet. Run ML Diagnostics to establish a baseline.")
    elif not best_opt:
        warnings.append("No optimized model experiment has been trained yet. Train models after applying optimization to compare baseline vs optimized metrics.")

    # Fairness comparison if >=2 runs or baseline vs latest
    fairness_comparison = None
    if len(fairness_history) >= 2:
        f_before = fairness_history[0]
        f_after = fairness_history[-1]
        mb = (f_before.get("result_json") or {}).get("model_fairness", {})
        ma = (f_after.get("result_json") or {}).get("model_fairness", {})
        if mb.get("status") == "completed" and ma.get("status") == "completed":
            dpd_d = _diff(mb.get("demographic_parity_difference"), ma.get("demographic_parity_difference"))
            eod_d = _diff(mb.get("equalized_odds_difference"), ma.get("equalized_odds_difference"))
            fairness_comparison = {
                "sensitive_column": f_after.get("sensitive_column"),
                "before": {
                    "demographic_parity_difference": mb.get("demographic_parity_difference"),
                    "demographic_parity_ratio": mb.get("demographic_parity_ratio"),
                    "equalized_odds_difference": mb.get("equalized_odds_difference"),
                },
                "after": {
                    "demographic_parity_difference": ma.get("demographic_parity_difference"),
                    "demographic_parity_ratio": ma.get("demographic_parity_ratio"),
                    "equalized_odds_difference": ma.get("equalized_odds_difference"),
                },
                "delta": {
                    "demographic_parity_difference": dpd_d,
                    "equalized_odds_difference": eod_d,
                },
            }
            if dpd_d is not None and dpd_d > 0.03:
                warnings.append(f"Demographic parity difference widened by {dpd_d:+.4f} in the latest fairness run.")

    if not tradeoffs:
        tradeoffs.append("Optimizing one objective (e.g., minority recall, fairness parity, or outlier robustness) frequently trades off against another metric such as raw accuracy or training variance.")

    return {
        "dataset_comparison": dataset_comparison,
        "class_distribution_comparison": class_distribution_comparison,
        "model_comparison": {
            "baseline_model": best_base,
            "optimized_model": best_opt,
            "metrics": model_metric_rows,
        },
        "fairness_comparison": fairness_comparison,
        "tradeoffs": tradeoffs,
        "warnings": warnings,
    }
