from typing import Literal
import pandas as pd
import numpy as np
from app.services.profiling import profile_dataset

Purpose = Literal["bi", "classification", "regression", "clustering", "forecasting", "reporting"]


def assess(df, purpose: Purpose, target=None, timestamp=None):
    profile = profile_dataset(df)
    checks = []
    supervised = purpose in {"classification", "regression", "forecasting"}
    model = supervised or purpose == "clustering"
    features = [c for c in df if not (supervised and c == target) and not (purpose == "forecasting" and c == timestamp)]

    def check(name, state, evidence, improve):
        checks.append({"name": name, "status": state, "evidence": evidence,
                       "suggestion": improve if state != "pass" else None})

    n = len(df)
    check("Sample size", "fail" if n < 2 and model else "warning" if model and n < 30 else "pass",
          f"{n} records. Modeling below 30 records triggers a review, not a power calculation.",
          "Collect more representative observations and check learning curves.")
    check("Completeness", "warning" if profile["missing_cells"] else "pass",
          f"{profile['missing_cells']} missing cells across {profile['missing_rows']} rows.",
          "Review missingness by source and field before filling any values.")
    check("Duplicate observations", "warning" if profile["duplicate_rows"] else "pass",
          f"{profile['duplicate_rows']} repeated rows beyond the first occurrence.",
          "Check the observation key and define the intended granularity.")
    consistency = profile["consistency"]
    issues = {item["column"] for key in ("mixed_type_columns", "inconsistent_categorical_columns")
              for item in consistency[key]}
    check("Field consistency", "warning" if issues else "pass", "Mixed formats or category variants in " +
          (", ".join(sorted(issues)) or "no flagged fields") + ".", "Define types and normalize approved labels.")
    high = [c["name"] for c in profile["columns"] if c["name"] in features and (
        c["inferred_type"] == "identifier_like" or (c["unique"] > 50 and c["inferred_type"] in {"text", "categorical"}))]
    check("Cardinality", "warning" if high else "pass", "Potential identifiers or text categories above 50 levels · " +
          (", ".join(high) or "none"), "Separate keys from inputs and group sparse categories where appropriate.")
    varied = [c for c in features if df[c].nunique() > 1]
    numeric = [c for c in varied if pd.api.types.is_numeric_dtype(df[c])]
    if model and purpose != "forecasting":
        check("Feature variance", "fail" if not varied else "warning" if len(varied) < len(features) else "pass",
              f"{len(varied)} of {len(features)} features have more than one observed value.",
              "Recover or omit invariant features.")
    if purpose in {"bi", "clustering"}:
        check("Numeric measures" if purpose == "bi" else "Distance inputs", "pass" if numeric else "warning",
              f"{len(numeric)} varying numeric fields.", "Define measures or encode categories before computing distances." if model
              else "Define count-based measures or supply numeric measures with units.")
    if supervised:
        if target not in df:
            check("Target", "missing", "No available target selected.", "Choose the field to predict.")
        else:
            y = df[target]
            counts = y.value_counts()
            valid = y.dropna()
            usable = len(counts) >= 2
            if purpose != "classification":
                usable = usable and pd.api.types.is_numeric_dtype(y) and np.isfinite(valid.astype(float)).all()
            check("Target suitability", "fail" if not usable else "warning" if y.isna().any() else "pass",
                  f"{len(valid)} observed labels, {len(counts)} distinct, type {y.dtype}.",
                  "Provide varying observed labels. Regression and forecasting require finite numeric values.")
            if purpose == "classification" and len(counts):
                check("Class support", "fail" if counts.min() < 2 else "warning" if counts.max() >= 2*counts.min() else "pass",
                      f"Smallest class {counts.min()}, largest {counts.max()}. Review ratios of 2 or above.",
                      "Collect minority cases and validate stratified splits before evaluating class weights.")
            copies = [c for c in features if (df[c].eq(y) | (df[c].isna() & y.isna())).fillna(False).all()]
            check("Target copies", "fail" if copies else "pass", "Exact copies · " + (", ".join(copies) or "none"),
                  "Exclude target copies and check when each field first becomes available.")
    if purpose == "forecasting":
        if timestamp not in df:
            check("Time axis", "missing", "No timestamp selected.", "Choose a timestamp distinct from the target.")
        else:
            time = pd.to_datetime(df[timestamp], format="mixed", errors="coerce", utc=True)
            invalid = time.isna().sum()
            repeated = time.duplicated().sum()
            bad = invalid or timestamp == target or pd.api.types.is_numeric_dtype(df[timestamp])
            check("Temporal ordering", "fail" if bad else "warning" if repeated or not time.is_monotonic_increasing else "pass",
                  f"{invalid} invalid, {repeated} repeated timestamps. Ordered · {time.is_monotonic_increasing}.",
                  "Use explicit date strings, resolve duplicate timestamps per series and sort before splitting.")
    return {"purpose": purpose, "checks": checks,
            "method": "Full selected version. Failures identify incompatible inputs. Warnings are review heuristics. "
                      "Missing information prevents assessment. Exact copies detect only one form of leakage. "
                      "These checks cannot establish representativeness or predictive performance."}
