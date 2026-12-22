import math
from typing import Any
import numpy as np
import pandas as pd
from app.core.config import settings
from app.services.loader import infer_column_type


def _num(value: Any, digits: int = 5) -> float | None:
    if value is None or pd.isna(value):
        return None
    f = float(value)
    if not math.isfinite(f):
        return None
    return round(f, digits)


def _detect_mixed_or_mistyped(series: pd.Series, inferred_type: str) -> dict[str, Any] | None:
    if inferred_type in {"numeric_continuous", "numeric_discrete", "boolean", "datetime", "empty"}:
        return None
    non_null = series.dropna().astype(str).str.strip()
    if non_null.empty:
        return None
    # Check numeric disguised as object/string
    numeric_parsed = pd.to_numeric(non_null, errors="coerce")
    numeric_ratio = float(numeric_parsed.notna().mean())
    if numeric_ratio >= 0.85:
        return {
            "issue": "numeric_stored_as_text",
            "numeric_parse_pct": round(numeric_ratio * 100, 1),
            "detail": f"{round(numeric_ratio * 100, 1)}% of non-null values parse as numbers, suggesting an incorrect string type or dirty non-numeric entries.",
        }
    if 0.10 <= numeric_ratio < 0.85:
        return {
            "issue": "mixed_numeric_and_text",
            "numeric_parse_pct": round(numeric_ratio * 100, 1),
            "detail": f"Mixed formats detected: {round(numeric_ratio * 100, 1)}% numeric values mixed with text strings.",
        }
    return None


def _detect_inconsistent_categories(series: pd.Series, inferred_type: str) -> list[dict[str, Any]]:
    if inferred_type not in {"categorical", "text"}:
        return []
    non_null = series.dropna().astype(str)
    if non_null.empty or non_null.nunique() > 300:
        return []
    groups: dict[str, set[str]] = {}
    for val in non_null.unique():
        norm = " ".join(val.strip().lower().split())
        groups.setdefault(norm, set()).add(val)
    collisions = []
    for norm, variants in groups.items():
        if len(variants) > 1:
            collisions.append({"normalized": norm, "variants": sorted(list(variants))[:6]})
    return collisions[:10]


def _numeric_histogram(clean: pd.Series, bins: int = 10) -> list[dict[str, Any]]:
    if clean.empty or clean.nunique() < 2:
        return []
    counts, edges = np.histogram(clean.to_numpy(dtype=float), bins=min(bins, max(2, int(clean.nunique()))))
    hist = []
    for i in range(len(counts)):
        hist.append(
            {
                "range": f"{round(float(edges[i]), 2)} – {round(float(edges[i + 1]), 2)}",
                "min": round(float(edges[i]), 4),
                "max": round(float(edges[i + 1]), 4),
                "count": int(counts[i]),
            }
        )
    return hist


def profile_dataset(df: pd.DataFrame) -> dict[str, Any]:
    rows, cols = df.shape
    total_cells = max(rows * cols, 1)
    nulls = df.isna()
    missing_by_col = nulls.sum()
    missing_cells = int(missing_by_col.sum())

    row_missing_counts = nulls.sum(axis=1)
    missing_rows = int((row_missing_counts > 0).sum())
    row_missing_pcts = (row_missing_counts / max(cols, 1)) * 100.0
    row_missing_buckets = {
        "complete_0_pct": int((row_missing_counts == 0).sum()),
        "low_1_to_20_pct": int(((row_missing_pcts > 0) & (row_missing_pcts <= 20)).sum()),
        "moderate_20_to_50_pct": int(((row_missing_pcts > 20) & (row_missing_pcts <= 50)).sum()),
        "severe_over_50_pct": int((row_missing_pcts > 50).sum()),
    }

    # Missingness patterns (combinations of missing columns across rows)
    cols_with_missing = [str(c) for c in df.columns if missing_by_col[c] > 0]
    missingness_patterns = []
    if cols_with_missing:
        indicator = nulls[cols_with_missing]
        pattern_counts = indicator.value_counts().head(8)
        for idx, count in pattern_counts.items():
            flags = idx if isinstance(idx, tuple) else (idx,)
            missing_cols_in_pattern = [cols_with_missing[i] for i, flag in enumerate(flags) if bool(flag)]
            if missing_cols_in_pattern:
                missingness_patterns.append(
                    {
                        "missing_columns": missing_cols_in_pattern,
                        "row_count": int(count),
                        "row_pct": round(float(count / max(rows, 1) * 100), 2),
                    }
                )

    del nulls, row_missing_counts, row_missing_pcts
    empty_columns = [str(c) for c in df.columns if int(missing_by_col[c]) == rows]
    duplicate_rows = int(df.duplicated().sum())
    duplicate_pct = round(float(duplicate_rows / max(rows, 1) * 100), 2)

    # Duplicate column definitions (identical values across two columns)
    duplicate_column_pairs = []
    col_list = list(df.columns)
    if len(col_list) <= 60:
        for i in range(len(col_list)):
            for j in range(i + 1, len(col_list)):
                if df[col_list[i]].equals(df[col_list[j]]):
                    duplicate_column_pairs.append([str(col_list[i]), str(col_list[j])])

    # Candidate duplicate composite combinations (e.g., pairs of non-numeric/id columns that look like entity keys)
    duplicate_combination_checks = []
    candidate_key_cols = [
        str(c)
        for c in df.columns
        if infer_column_type(df[c]) in {"identifier_like", "categorical", "numeric_discrete"}
        and df[c].nunique(dropna=True) > 1
    ][:6]
    if len(candidate_key_cols) >= 2:
        for i in range(min(3, len(candidate_key_cols))):
            for j in range(i + 1, min(4, len(candidate_key_cols))):
                pair = [candidate_key_cols[i], candidate_key_cols[j]]
                dup_pair = int(df.duplicated(subset=pair).sum())
                if 0 < dup_pair < rows * 0.5:
                    duplicate_combination_checks.append(
                        {
                            "columns": pair,
                            "duplicate_combinations": dup_pair,
                            "duplicate_pct": round(float(dup_pair / max(rows, 1) * 100), 2),
                        }
                    )

    columns_profile: list[dict[str, Any]] = []
    constant_columns: list[str] = []
    near_constant_columns: list[dict[str, Any]] = []
    high_cardinality_columns: list[dict[str, Any]] = []
    mixed_type_columns: list[dict[str, Any]] = []
    inconsistent_categorical_columns: list[dict[str, Any]] = []
    outlier_summary: list[dict[str, Any]] = []
    robust_cols = set()
    outlier_pcts: list[float] = []
    skew_flags: list[dict[str, Any]] = []

    numeric_cols_for_corr: list[str] = []

    for col in df.columns:
        s = df[col]
        inferred = infer_column_type(s)
        non_null = s.dropna()
        missing = int(missing_by_col[col])
        missing_pct = round(float(missing / max(rows, 1) * 100), 2)
        nunique = int(non_null.nunique())
        unique_pct = round(float(nunique / max(rows, 1) * 100), 2)

        if nunique <= 1 and len(non_null) > 0:
            constant_columns.append(str(col))
        elif len(non_null) >= 10:
            top_freq = int(non_null.value_counts().iloc[0])
            dom_pct = round(float(top_freq / len(non_null) * 100), 2)
            if dom_pct >= 98.0:
                near_constant_columns.append({"column": str(col), "dominant_pct": dom_pct})

        if inferred == "categorical" and (nunique > 50 or (rows >= 50 and unique_pct > 50.0)):
            high_cardinality_columns.append({"column": str(col), "unique": nunique, "unique_pct": unique_pct})

        mixed_issue = _detect_mixed_or_mistyped(s, inferred)
        if mixed_issue:
            mixed_type_columns.append({"column": str(col), **mixed_issue})

        cat_collisions = _detect_inconsistent_categories(s, inferred)
        if cat_collisions:
            inconsistent_categorical_columns.append({"column": str(col), "collisions": cat_collisions})

        col_entry: dict[str, Any] = {
            "name": str(col),
            "dtype": str(s.dtype),
            "inferred_type": inferred,
            "missing": missing,
            "missing_pct": missing_pct,
            "unique": nunique,
            "unique_pct": unique_pct,
            "is_constant": str(col) in constant_columns,
            "outliers": None,
            "outlier_methods": None,
            "stats": None,
            "distribution": [],
            "top_values": [],
            "consistency_flags": [],
        }

        if mixed_issue:
            col_entry["consistency_flags"].append(mixed_issue["issue"])
        if cat_collisions:
            col_entry["consistency_flags"].append("inconsistent_category_labels")
        if str(col) in constant_columns:
            col_entry["consistency_flags"].append("constant_column")

        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            clean = non_null.astype(float)
            clean = clean[np.isfinite(clean)]
            if len(clean) > 0:
                numeric_cols_for_corr.append(str(col))
                q1, q3 = clean.quantile([0.25, 0.75])
                iqr = float(q3 - q1)
                med = float(clean.median())
                mad = float(np.median(np.abs(clean - med)))
                mean = float(clean.mean())
                std = float(clean.std(ddof=1)) if len(clean) > 1 else 0.0
                skew = _num(clean.skew(), 4) if len(clean) >= 3 else None
                kurt = _num(clean.kurt(), 4) if len(clean) >= 4 else None

                iqr_mask = (clean < q1 - 1.5 * iqr) | (clean > q3 + 1.5 * iqr)
                iqr_count = int(iqr_mask.sum())

                z_applicable = skew is not None and abs(skew) <= 1.0 and std > 0
                if std > 0:
                    z_scores = np.abs((clean - mean) / std)
                    z_count = int((z_scores > 3.0).sum())
                else:
                    z_count = 0

                if mad > 0:
                    mod_z = np.abs(0.6745 * (clean - med) / mad)
                    mad_count = int((mod_z > 3.5).sum())
                else:
                    mad_count = iqr_count

                robust_pct = round(float(mad_count / len(clean) * 100), 2)
                if len(clean) >= 4 and (mad > 0 or iqr > 0):
                    robust_cols.add(col)
                    outlier_pcts.append(robust_pct)

                col_entry["outliers"] = iqr_count
                col_entry["outlier_methods"] = {
                    "iqr_count": iqr_count,
                    "iqr_pct": round(float(iqr_count / len(clean) * 100), 2),
                    "zscore_count": z_count,
                    "zscore_applicable": z_applicable,
                    "mad_robust_count": mad_count,
                    "mad_robust_pct": robust_pct,
                }
                col_entry["stats"] = {
                    "mean": _num(mean),
                    "median": _num(med),
                    "std": _num(std),
                    "min": _num(clean.min()),
                    "max": _num(clean.max()),
                    "q1": _num(q1),
                    "q3": _num(q3),
                    "iqr": _num(iqr),
                    "mad": _num(mad),
                    "skewness": skew,
                    "kurtosis": kurt,
                }
                col_entry["distribution"] = _numeric_histogram(clean)

                if iqr_count > 0 or mad_count > 0:
                    outlier_summary.append(
                        {
                            "column": str(col),
                            "iqr_outliers": iqr_count,
                            "zscore_outliers": z_count,
                            "zscore_appropriate": z_applicable,
                            "mad_outliers": mad_count,
                            "robust_outlier_pct": robust_pct,
                        }
                    )
                if skew is not None and abs(skew) >= 1.0:
                    skew_flags.append({"column": str(col), "skewness": skew, "direction": "right" if skew > 0 else "left"})
        else:
            counts = s.astype("string").fillna("<missing>").value_counts().head(10)
            col_entry["top_values"] = [
                {"value": str(k), "count": int(v), "pct": round(float(v / max(rows, 1) * 100), 2)}
                for k, v in counts.items()
            ]
            col_entry["distribution"] = [{"range": str(k), "count": int(v)} for k, v in counts.head(8).items()]

        columns_profile.append(col_entry)

    # Correlation matrix on numeric columns (limit to top 20 numeric cols for readability & speed)
    corr_cols = numeric_cols_for_corr[:20]
    correlation_matrix: dict[str, Any] = {"columns": [], "matrix": [], "high_correlations": []}
    if len(corr_cols) >= 2:
        corr_df = df[corr_cols].corr(method="pearson")
        correlation_matrix["columns"] = corr_cols
        correlation_matrix["matrix"] = [
            [_num(corr_df.iloc[i, j], 3) for j in range(len(corr_cols))]
            for i in range(len(corr_cols))
        ]
        pairs = []
        for i in range(len(corr_cols)):
            for j in range(i + 1, len(corr_cols)):
                r_val = float(corr_df.iloc[i, j])
                if abs(r_val) >= 0.7:
                    pairs.append(
                        {
                            "col_a": corr_cols[i],
                            "col_b": corr_cols[j],
                            "pearson_r": round(r_val, 3),
                        }
                    )
        correlation_matrix["high_correlations"] = sorted(pairs, key=lambda x: abs(x["pearson_r"]), reverse=True)[:15]

    # Documented Health Score Formula (0 - 100)
    completeness_score = max(0.0, 100.0 * (1.0 - missing_cells / total_cells))
    uniqueness_score = max(0.0, 100.0 - duplicate_pct * 2.5)
    consistency_penalties = (
        len(empty_columns) * 15.0
        + len(mixed_type_columns) * 10.0
        + len(inconsistent_categorical_columns) * 8.0
        + len(constant_columns) * 5.0
    )
    consistency_score = max(0.0, 100.0 - (consistency_penalties / max(cols, 1)) * 3.5)
    avg_outlier_pct = float(np.mean(outlier_pcts)) if outlier_pcts else 0.0
    outlier_stability_score = max(0.0, 100.0 - avg_outlier_pct * 2.0)

    num_count = max(len(numeric_cols_for_corr), 1)
    skew_penalty = (len(skew_flags) / num_count) * 25.0
    high_card_penalty = (len(high_cardinality_columns) / max(cols, 1)) * 35.0
    structural_readiness_score = max(0.0, 100.0 - skew_penalty - high_card_penalty)

    weights = list(settings.health_weights)
    if not outlier_pcts:
        weights[3] = 0
    weights = [w / sum(weights) for w in weights]
    scores = (completeness_score, uniqueness_score, consistency_score, outlier_stability_score, structural_readiness_score)
    health_score = round(sum(w * v for w, v in zip(weights, scores)), 1)

    health_breakdown = {
        "formula": "0.35*Completeness + 0.20*Uniqueness + 0.20*Consistency + 0.15*OutlierStability + 0.10*StructuralReadiness",
        "overall_score": health_score,
        "components": [
            {"name": "Completeness", "weight": 0.35, "score": round(completeness_score, 1), "detail": f"{missing_cells} missing cells ({round(missing_cells / total_cells * 100, 2)}%)"},
            {"name": "Uniqueness", "weight": 0.20, "score": round(uniqueness_score, 1), "detail": f"{duplicate_rows} duplicate rows ({duplicate_pct}%)"},
            {"name": "Consistency", "weight": 0.20, "score": round(consistency_score, 1), "detail": f"{len(empty_columns)} empty, {len(mixed_type_columns)} mixed-type, {len(inconsistent_categorical_columns)} inconsistent categories, {len(constant_columns)} constant"},
            {"name": "Outlier Stability", "weight": 0.15, "score": round(outlier_stability_score, 1), "detail": f"{round(avg_outlier_pct, 2)}% average MAD robust outlier rate across numeric features"},
            {"name": "Structural Readiness", "weight": 0.10, "score": round(structural_readiness_score, 1), "detail": f"{len(skew_flags)} highly skewed numeric columns, {len(high_cardinality_columns)} high-cardinality categorical columns"},
        ],
    }

    evidence = [
        (cols_with_missing, "100 × observed cells / total cells", "Check missing fields at the source before imputing."),
        (col_list if duplicate_rows else [], "100 − 2.5 × duplicate row percentage", "Verify repeated events against business keys before removing them."),
        (empty_columns + constant_columns + [c["column"] for c in mixed_type_columns + inconsistent_categorical_columns],
         "100 − 3.5 × (15 × empty + 10 × mixed + 8 × inconsistent + 5 × constant) / columns", "Standardize types and review constant fields."),
        ([o["column"] for o in outlier_summary if o["column"] in robust_cols and o["mad_outliers"]],
         "100 − 2 × mean outlier percentage (modified Z above 3.5, IQR fallback, at least four finite values with spread)", "Check rare observations against domain limits. They may be valid."),
        ([c["column"] for c in skew_flags + high_cardinality_columns],
         "100 − 25 × skewed numeric fraction − 35 × high-cardinality fraction of columns", "Check identifiers and long tails before encoding."),
    ]
    for i, (comp, (affected, calculation, action)) in enumerate(zip(health_breakdown["components"], evidence)):
        comp.update(weight=weights[i], applicable=bool(weights[i]), columns=sorted(set(affected)),
                    calculation=calculation, action=action, points_lost=round(weights[i] * (100 - scores[i]), 3))
        if not weights[i]:
            comp.update(score=None, detail="No eligible numeric observations. Weight redistributed.")
    health_breakdown["scope"] = f"All {rows} rows. Components have a floor of zero. Weights are normalized across applicable checks."
    health_breakdown["formula"] = " + ".join(
        f"{c['weight']:.4g} × {c['name']}" for c in health_breakdown["components"] if c["applicable"]
    )

    return {
        "rows": int(rows),
        "columns_count": int(cols),
        "total_cells": int(total_cells),
        "missing_cells": missing_cells,
        "missing_pct": round(float(missing_cells / total_cells * 100), 2),
        "missing_rows": missing_rows,
        "missing_rows_pct": round(float(missing_rows / max(rows, 1) * 100), 2),
        "row_missing_buckets": row_missing_buckets,
        "missingness_patterns": missingness_patterns,
        "empty_columns": empty_columns,
        "duplicate_rows": duplicate_rows,
        "duplicate_pct": duplicate_pct,
        "duplicate_column_pairs": duplicate_column_pairs,
        "duplicate_combination_checks": duplicate_combination_checks,
        "completeness_pct": round(completeness_score, 2),
        "quality_score": health_score,
        "health_score_breakdown": health_breakdown,
        "memory_mb": round(float(df.memory_usage(deep=True).sum() / (1024**2)), 3),
        "consistency": {
            "constant_columns": constant_columns,
            "near_constant_columns": near_constant_columns,
            "high_cardinality_columns": high_cardinality_columns,
            "mixed_type_columns": mixed_type_columns,
            "inconsistent_categorical_columns": inconsistent_categorical_columns,
            "skewed_columns": skew_flags,
        },
        "outliers": outlier_summary,
        "correlation_matrix": correlation_matrix,
        "columns": columns_profile,
    }
