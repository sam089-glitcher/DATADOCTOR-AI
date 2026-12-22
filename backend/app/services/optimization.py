from typing import Any
import warnings
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.feature_selection import SelectKBest, f_classif, f_regression
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, OrdinalEncoder, RobustScaler, StandardScaler
from app.services.profiling import profile_dataset


IMBALANCE_METHODS = {
    "smote",
    "smotenc",
    "adasyn",
    "random_oversampling",
    "random_undersampling",
    "class_weight",
}


def recommend_optimization_steps(df: pd.DataFrame, target_column: str | None = None, profile=None) -> list[dict[str, Any]]:
    prof = profile or profile_dataset(df)
    steps: list[dict[str, Any]] = []

    if prof["duplicate_rows"] > 0:
        steps.append(
            {
                "category": "deduplication",
                "method": "remove_exact_duplicates",
                "target_columns": [],
                "parameters": {},
                "reason": f"{prof['duplicate_rows']} exact duplicate rows detected ({prof['duplicate_pct']}%).",
            }
        )

    # Constant columns
    const_cols = prof["consistency"]["constant_columns"] + prof["empty_columns"]
    const_cols = [c for c in const_cols if c != target_column]
    if const_cols and len(const_cols) < len(df.columns):
        steps.append(
            {
                "category": "feature_processing",
                "method": "variance_threshold",
                "target_columns": [c for c in const_cols if c != target_column],
                "parameters": {"threshold": 0.0},
                "reason": f"{len(const_cols)} empty or zero-variance column(s) carry no predictive signal.",
            }
        )

    # Missingness indicators & imputation
    feature_cols = [c for c in df.columns if c != target_column]
    num_missing = [
        c
        for c in feature_cols
        if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c]) and df[c].isna().any()
    ]
    cat_missing = [c for c in feature_cols if c not in num_missing and df[c].isna().any()]

    high_miss_cols = [
        c["name"] for c in prof["columns"] if c["name"] != target_column and c["missing_pct"] >= 5.0
    ]
    if high_miss_cols:
        steps.append(
            {
                "category": "missing_data",
                "method": "missingness_indicators",
                "target_columns": high_miss_cols,
                "parameters": {},
                "reason": "Columns with >=5% missingness benefit from explicit missingness flags in case missingness is informative.",
            }
        )
    if num_missing:
        steps.append(
            {
                "category": "missing_data",
                "method": "median_imputation",
                "target_columns": num_missing,
                "parameters": {},
                "reason": "Median imputation is robust to numeric skewness and extreme values.",
            }
        )
    if cat_missing:
        steps.append(
            {
                "category": "missing_data",
                "method": "mode_imputation",
                "target_columns": cat_missing,
                "parameters": {},
                "reason": "Most-frequent category imputation preserves valid categorical support.",
            }
        )

    # Outliers are optional. Review against domain limits before clipping.
    outlier_cols = [o["column"] for o in prof["outliers"] if o["column"] != target_column and o["robust_outlier_pct"] >= 2.0]
    if outlier_cols:
        steps.append(
            {
                "category": "outliers",
                "method": "winsorization",
                "target_columns": outlier_cols,
                "parameters": {"lower_quantile": 0.01, "upper_quantile": 0.99},
                "reason": "Review extreme values first. Clipping can suppress legitimate rare events and reduce variance.",
            }
        )

    # Imbalance hint if target is classification & imbalanced
    if target_column and target_column in df.columns:
        y_clean = df[target_column].dropna()
        if y_clean.nunique() <= 15:
            vc = y_clean.astype(str).value_counts()
            if len(vc) >= 2 and (vc.max() / max(vc.min(), 1)) >= 1.5:
                has_cat = any(not pd.api.types.is_numeric_dtype(df[c]) for c in feature_cols)
                method = "smotenc" if (has_cat and vc.min() >= 6) else ("smote" if vc.min() >= 6 else "class_weight")
                steps.append(
                    {
                        "category": "imbalance",
                        "method": method,
                        "target_columns": [target_column],
                        "parameters": {"applied_in_training_pipeline_only": True},
                        "reason": f"Class imbalance ratio {round(float(vc.max() / vc.min()), 2)}:1 detected; select this method in ML Diagnostics to evaluate it.",
                    }
                )

    return steps


def _summarize_df(df: pd.DataFrame) -> dict[str, Any]:
    prof = profile_dataset(df)
    total_iqr_outliers = sum(o["iqr_outliers"] for o in prof["outliers"])
    return {
        "rows": prof["rows"],
        "columns_count": prof["columns_count"],
        "missing_cells": prof["missing_cells"],
        "missing_pct": prof["missing_pct"],
        "duplicate_rows": prof["duplicate_rows"],
        "duplicate_pct": prof["duplicate_pct"],
        "total_iqr_outliers": int(total_iqr_outliers),
        "health_score": prof["quality_score"],
        "empty_columns_count": len(prof["empty_columns"]),
        "constant_columns_count": len(prof["consistency"]["constant_columns"]),
    }


def _get_train_fit_indices(df: pd.DataFrame, target_column: str | None) -> pd.Index:
    if len(df) < 10:
        return df.index
    if target_column and target_column in df.columns:
        y = df[target_column]
        valid = y.dropna()
        if len(valid) >= 10 and (not pd.api.types.is_numeric_dtype(valid) or valid.nunique() <= 15):
            vc = valid.astype(str).value_counts()
            if 2 <= len(vc) <= np.ceil(len(df) * 0.2) and int(vc.min()) >= 2 and len(valid) == len(df):
                tr_idx, _ = train_test_split(df.index, test_size=0.2, random_state=42, stratify=valid.astype(str))
                return tr_idx
    tr_idx, _ = train_test_split(df.index, test_size=0.2, random_state=42)
    return tr_idx


def _resolve_columns(df: pd.DataFrame, requested: list[str], target_column: str | None, numeric_only: bool = False, categorical_only: bool = False) -> list[str]:
    if requested:
        cols = [c for c in requested if c in df.columns and c != target_column]
    else:
        cols = [c for c in df.columns if c != target_column]
    if numeric_only:
        cols = [c for c in cols if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])]
    if categorical_only:
        cols = [c for c in cols if not pd.api.types.is_numeric_dtype(df[c]) or pd.api.types.is_bool_dtype(df[c])]
    return cols


def execute_optimization_pipeline(
    df: pd.DataFrame,
    steps: list[dict[str, Any]],
    target_column: str | None = None,
    task_type: str = "auto",
    accept_recommended: bool = False,
) -> dict[str, Any]:
    from fastapi import HTTPException
    if target_column and target_column not in df.columns:
        raise HTTPException(422, "Select a target present in the source version.")
    working = df.copy()
    before_summary = _summarize_df(working)

    if accept_recommended and not steps:
        steps = recommend_optimization_steps(working, target_column)

    train_idx = _get_train_fit_indices(working, target_column)
    records: list[dict[str, Any]] = []
    warnings_list: list[str] = []
    pipeline_steps_desc: list[str] = []
    configured_imbalance_method: str | None = None

    for order, step in enumerate(steps, start=1):
        category = step["category"]
        method = step["method"]
        req_cols = list(step.get("target_columns") or [])
        params = dict(step.get("parameters") or {})
        impact: dict[str, Any] = {}

        if category == "deduplication" and method == "remove_exact_duplicates":
            before_rows = len(working)
            working = working.drop_duplicates().reset_index(drop=True)
            train_idx = _get_train_fit_indices(working, target_column)
            removed = before_rows - len(working)
            impact = {"rows_removed": int(removed)}
            pipeline_steps_desc.append(f"Deduplication(removed={removed})")

        elif category == "missing_data":
            if method == "missingness_indicators":
                cols = _resolve_columns(working, req_cols, target_column)
                added = []
                for col in cols:
                    if working[col].isna().any():
                        ind_name = f"{col}__is_missing"
                        if ind_name in working.columns:
                            raise HTTPException(422, "Missing indicator name already exists. Rename the conflicting column.")
                        working[ind_name] = working[col].isna().astype(int)
                        added.append(ind_name)
                impact = {"indicators_added": added, "count": len(added)}
                pipeline_steps_desc.append(f"MissingIndicator(cols={len(added)})")

            elif method in {"mean_imputation", "median_imputation", "mode_imputation", "constant_imputation"}:
                num_only = method in {"mean_imputation", "median_imputation"}
                cols = _resolve_columns(working, req_cols, target_column, numeric_only=num_only)
                cols = [c for c in cols if working[c].isna().any() and working.loc[working.index.isin(train_idx), c].notna().any()]
                if not cols:
                    impact = {"skipped": True, "reason": "No applicable columns with usable non-null values."}
                else:
                    strategy_map = {
                        "mean_imputation": "mean",
                        "median_imputation": "median",
                        "mode_imputation": "most_frequent",
                        "constant_imputation": "constant",
                    }
                    imp_kwargs: dict[str, Any] = {"strategy": strategy_map[method]}
                    if method == "constant_imputation":
                        imp_kwargs["fill_value"] = params.get("fill_value", "Missing" if not num_only else 0)
                    imputer = SimpleImputer(**imp_kwargs)
                    fit_subset = working.loc[working.index.isin(train_idx), cols]
                    imputer.fit(fit_subset)
                    before_miss = int(working[cols].isna().sum().sum())
                    imputed_arr = imputer.transform(working[cols])
                    for idx_c, col_name in enumerate(cols):
                        working[col_name] = imputed_arr[:, idx_c]
                        if num_only:
                            working[col_name] = pd.to_numeric(working[col_name], errors="coerce")
                    after_miss = int(working[cols].isna().sum().sum())
                    impact = {"columns": cols, "missing_filled": int(before_miss - after_miss), "fit_split": "train_only_80pct"}
                    pipeline_steps_desc.append(f"SimpleImputer({strategy_map[method]}, cols={len(cols)}, fit=train_only)")
            else:
                warnings_list.append(f"Unknown missing_data method '{method}' skipped.")
                continue

        elif category == "outliers":
            cols = _resolve_columns(working, req_cols, target_column, numeric_only=True)
            cols = [c for c in cols if working[c].dropna().shape[0] >= 5]
            if not cols:
                impact = {"skipped": True, "reason": "No numeric columns available for outlier handling."}
            elif method in {"iqr_capping", "winsorization"}:
                capped_total = 0
                bounds_used = {}
                fit_df = working.loc[working.index.isin(train_idx)]
                lq = float(params.get("lower_quantile", 0.01))
                uq = float(params.get("upper_quantile", 0.99))
                for col in cols:
                    s_fit = fit_df[col].dropna().astype(float)
                    if s_fit.empty:
                        continue
                    if method == "iqr_capping":
                        q1, q3 = s_fit.quantile([0.25, 0.75])
                        iqr = float(q3 - q1)
                        low, high = float(q1 - 1.5 * iqr), float(q3 + 1.5 * iqr)
                    else:
                        low, high = float(s_fit.quantile(lq)), float(s_fit.quantile(uq))
                    valid_col = working[col].notna()
                    clipped_count = int(((working.loc[valid_col, col] < low) | (working.loc[valid_col, col] > high)).sum())
                    working.loc[valid_col, col] = working.loc[valid_col, col].clip(lower=low, upper=high)
                    capped_total += clipped_count
                    bounds_used[col] = [round(low, 4), round(high, 4)]
                impact = {"columns": cols, "values_capped": capped_total, "bounds_sample": dict(list(bounds_used.items())[:6]), "fit_split": "train_only_80pct"}
                pipeline_steps_desc.append(f"{method}(cols={len(cols)}, capped={capped_total}, fit=train_only)")
            elif method == "robust_scaling":
                non_na_cols = [c for c in cols if not working[c].isna().any()]
                if not non_na_cols:
                    for c in cols:
                        med = working.loc[working.index.isin(train_idx), c].median()
                        working[c] = working[c].fillna(med if pd.notna(med) else 0.0)
                    non_na_cols = cols
                scaler = RobustScaler()
                scaler.fit(working.loc[working.index.isin(train_idx), non_na_cols])
                working[non_na_cols] = scaler.transform(working[non_na_cols])
                impact = {"columns": non_na_cols, "fit_split": "train_only_80pct"}
                pipeline_steps_desc.append(f"RobustScaler(cols={len(non_na_cols)}, fit=train_only)")
            else:
                warnings_list.append(f"Unknown outliers method '{method}' skipped.")
                continue

        elif category == "feature_processing":
            if method in {"standard_scaler", "minmax_scaler"}:
                cols = _resolve_columns(working, req_cols, target_column, numeric_only=True)
                if not cols:
                    impact = {"skipped": True, "reason": "No numeric columns found."}
                else:
                    for c in cols:
                        if working[c].isna().any():
                            med = working.loc[working.index.isin(train_idx), c].median()
                            working[c] = working[c].fillna(med if pd.notna(med) else 0.0)
                    scaler = StandardScaler() if method == "standard_scaler" else MinMaxScaler()
                    scaler.fit(working.loc[working.index.isin(train_idx), cols])
                    working[cols] = scaler.transform(working[cols])
                    impact = {"columns": cols, "fit_split": "train_only_80pct"}
                    pipeline_steps_desc.append(f"{scaler.__class__.__name__}(cols={len(cols)}, fit=train_only)")

            elif method in {"one_hot_encoder", "ordinal_encoder"}:
                cols = _resolve_columns(working, req_cols, target_column, categorical_only=True)
                cols = [c for c in cols if not working[c].isna().all()]
                if not cols:
                    impact = {"skipped": True, "reason": "No categorical columns found."}
                else:
                    for c in cols:
                        working[c] = working[c].fillna("Missing").astype(str)
                    fit_df = working.loc[working.index.isin(train_idx), cols]
                    if method == "one_hot_encoder":
                        max_cat = max(2, min(100, int(params.get("max_categories", 25))))
                        ohe = OneHotEncoder(handle_unknown="ignore", max_categories=max_cat, sparse_output=False)
                        ohe.fit(fit_df)
                        if len(ohe.get_feature_names_out()) * len(working) > 5_000_000:
                            raise HTTPException(422, "Too many encoded cells. Reduce categories or use ordinal encoding.")
                        encoded = ohe.transform(working[cols])
                        # Safer exact feature naming via get_feature_names_out
                        out_names = [str(n) for n in ohe.get_feature_names_out(cols)]
                        enc_df = pd.DataFrame(encoded, columns=out_names, index=working.index)
                        working = pd.concat([working.drop(columns=cols), enc_df], axis=1)
                        impact = {"encoded_columns": cols, "new_columns_created": len(out_names), "fit_split": "train_only_80pct"}
                        pipeline_steps_desc.append(f"OneHotEncoder(in={len(cols)}, out={len(out_names)}, fit=train_only)")
                    else:
                        oe = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
                        oe.fit(fit_df)
                        working[cols] = oe.transform(working[cols])
                        impact = {"encoded_columns": cols, "fit_split": "train_only_80pct"}
                        pipeline_steps_desc.append(f"OrdinalEncoder(cols={len(cols)}, fit=train_only)")

            elif method == "variance_threshold":
                cols = _resolve_columns(working, req_cols, target_column)
                # Drop completely empty or zero-variance columns; for numeric use VarianceThreshold
                dropped = []
                thr = float(params.get("threshold", 0.0))
                num_cols = [c for c in cols if pd.api.types.is_numeric_dtype(working[c]) and not pd.api.types.is_bool_dtype(working[c])]
                cat_cols = [c for c in cols if c not in num_cols]
                for c in cat_cols:
                    if working[c].dropna().nunique() <= 1:
                        dropped.append(c)
                if num_cols:
                    fit_num = working.loc[working.index.isin(train_idx), num_cols].copy()
                    for c in num_cols:
                        if fit_num[c].isna().all():
                            dropped.append(c)
                        else:
                            fit_num[c] = fit_num[c].fillna(fit_num[c].median())
                    usable_num = [c for c in num_cols if c not in dropped]
                    if usable_num:
                        # A selection of all-constant columns is a valid review request.
                        variance = fit_num[usable_num].var(ddof=0)
                        dropped.extend(c for c in usable_num if variance[c] <= thr)
                if len(dropped) == len(working.columns):
                    raise HTTPException(422, "Keep at least one column in the saved dataset.")
                if dropped:
                    working = working.drop(columns=dropped)
                impact = {"dropped_columns": dropped, "count": len(dropped), "fit_split": "train_only_80pct"}
                pipeline_steps_desc.append(f"VarianceThreshold(dropped={len(dropped)})")

            elif method == "feature_selection":
                if not target_column or target_column not in working.columns:
                    warnings_list.append("Feature selection requires a target column; step skipped.")
                    continue
                num_cols = _resolve_columns(working, req_cols, target_column, numeric_only=True)
                if len(num_cols) < 2:
                    impact = {"skipped": True, "reason": "At least 2 numeric features are needed for SelectKBest."}
                else:
                    k = min(len(num_cols), max(1, int(params.get("k", max(1, len(num_cols) // 2)))))
                    fit_df = working.loc[working.index.isin(train_idx)].dropna(subset=[target_column]).copy()
                    X_fit = fit_df[num_cols].copy()
                    for c in num_cols:
                        X_fit[c] = X_fit[c].fillna(X_fit[c].median() if pd.notna(X_fit[c].median()) else 0.0)
                    y_fit = fit_df[target_column]
                    is_clf = task_type == "classification" or (task_type == "auto" and (not pd.api.types.is_numeric_dtype(y_fit) or y_fit.nunique() <= 15))
                    score_fn = f_classif if is_clf else f_regression
                    y_vec = y_fit.astype("category").cat.codes if is_clf else pd.to_numeric(y_fit, errors="coerce").fillna(0.0)
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        selector = SelectKBest(score_func=score_fn, k=k)
                        selector.fit(X_fit, y_vec)
                    keep_mask = selector.get_support()
                    dropped = [c for c, keep in zip(num_cols, keep_mask) if not keep]
                    kept = [c for c, keep in zip(num_cols, keep_mask) if keep]
                    if dropped:
                        working = working.drop(columns=dropped)
                    impact = {"kept_columns": kept, "dropped_columns": dropped, "fit_split": "train_only_80pct"}
                    pipeline_steps_desc.append(f"SelectKBest(k={k}, dropped={len(dropped)}, fit=train_only)")

            elif method == "pca":
                num_cols = _resolve_columns(working, req_cols, target_column, numeric_only=True)
                if len(num_cols) < 2:
                    impact = {"skipped": True, "reason": "PCA requires at least 2 numeric features."}
                else:
                    n_comp = min(len(num_cols), max(1, int(params.get("n_components", min(5, max(2, len(num_cols) // 2))))))
                    for c in num_cols:
                        if working[c].isna().any():
                            med = working.loc[working.index.isin(train_idx), c].median()
                            working[c] = working[c].fillna(med if pd.notna(med) else 0.0)
                    scaler = StandardScaler()
                    fit_vals = scaler.fit_transform(working.loc[working.index.isin(train_idx), num_cols])
                    all_vals = scaler.transform(working[num_cols])
                    pca = PCA(n_components=n_comp, random_state=42)
                    pca.fit(fit_vals)
                    pcs = pca.transform(all_vals)
                    pc_cols = [f"pca_component_{i + 1}" for i in range(n_comp)]
                    pc_df = pd.DataFrame(pcs, columns=pc_cols, index=working.index)
                    working = pd.concat([working.drop(columns=num_cols), pc_df], axis=1)
                    explained = round(float(np.sum(pca.explained_variance_ratio_) * 100), 2)
                    impact = {"input_features": len(num_cols), "components": n_comp, "explained_variance_pct": explained, "fit_split": "train_only_80pct"}
                    pipeline_steps_desc.append(f"PCA(n_components={n_comp}, variance={explained}%, fit=train_only)")
            else:
                warnings_list.append(f"Unknown feature_processing method '{method}' skipped.")
                continue

        elif category == "imbalance":
            if method in IMBALANCE_METHODS:
                configured_imbalance_method = method
                impact = {
                    "configured_for_training": method,
                    "raw_rows_modified": False,
                    "note": "This preference is recorded only. Select it in ML Diagnostics for fold-local training.",
                }
                pipeline_steps_desc.append(f"TrainingImbalanceHandler({method}, train_folds_only)")
                warnings_list.append(
                    f"Imbalance method '{method}' is a recommendation. Select it in ML Diagnostics to use it."
                )
            else:
                warnings_list.append(f"Unknown imbalance method '{method}' skipped.")
                continue

        records.append(
            {
                "step_order": order,
                "category": category,
                "method": method,
                "target_columns": req_cols,
                "parameters": params,
                "impact": impact,
            }
        )

    if working.empty or not working.columns.is_unique or len(records) != len(steps):
        raise HTTPException(422, "Select supported transformations that leave distinct columns and at least one row.")
    after_summary = _summarize_df(working)
    return {
        "transformed_df": working,
        "before_summary": before_summary,
        "after_summary": after_summary,
        "transformations": records,
        "configured_imbalance_method": configured_imbalance_method,
        "pipeline_summary": {
            "steps": pipeline_steps_desc,
            "leakage_guard": "Export estimates use a fixed split (all rows for fewer than ten). Refit preprocessing within each fold for model evaluation.",
            "configured_imbalance_method": configured_imbalance_method,
        },
        "warnings": warnings_list,
    }
