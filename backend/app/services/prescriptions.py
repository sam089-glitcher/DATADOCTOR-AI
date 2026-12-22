"""Evidence for profile findings. Counts describe the unmodified source version."""
import pandas as pd


def prescribe(df, profile, target):
    items = []
    n = len(df)

    def add(issue, columns, count, evidence, why, action, alternative, risk, expected=None,
            severity="warning", limitation="The data alone cannot establish the cause."):
        items.append(dict(issue=issue, columns=columns, affected_records=int(count), evidence=evidence,
                          explanation=why, recommendation=action, alternative=alternative, side_effect=risk,
                          expected=expected, severity=severity, limitation=limitation))

    duplicates = profile["duplicate_rows"]
    if duplicates:
        add("Repeated rows", list(df.columns), duplicates, f"{duplicates} of {n} rows repeat an earlier row.",
            "Repeated observations can overweight frequent cases.", "Review keys before exact deduplication.",
            "Keep legitimate repeats or reconcile by event ID.", "Identical independent events can be lost.",
            f"Exact deduplication alone removes {duplicates} rows and leaves {n-duplicates}.")
    for row in profile["columns"]:
        col, missing = row["name"], row["missing"]
        if missing == n or row["is_constant"]:
            add("Empty column" if missing == n else "Constant column", [col], n,
                f"{row['unique']} distinct non-null values across {n} records.",
                "There is no observed variation among recorded values.",
                "Recover the source labels." if col == target else "Consider excluding this field for modeling.",
                "Retain for future batches or reporting.", "Removing a column can break downstream schemas.",
                None if col == target else "Excluding the field reduces width by one.", "critical" if col == target else "warning")
        if 0 < missing < n:
            numeric = pd.api.types.is_numeric_dtype(df[col]) and not pd.api.types.is_bool_dtype(df[col])
            add("Missing labels" if col == target else "Missing values", [col], missing,
                f"{missing} of {n} records ({row['missing_pct']}%) lack this field.",
                "Incomplete fields can bias summaries and exclude records from training.",
                "Collect verified labels." if col == target else
                ("Review median imputation." if numeric else "Review most-frequent-value imputation."),
                "Preserve nulls and track missingness separately.", "Imputation can shrink variance or amplify common categories.",
                None if col == target else f"At most {missing} fewer missing cells if a training value is available.",
                "critical" if col == target or missing * 2 >= n else "warning")
    for a, b in profile["duplicate_column_pairs"]:
        add("Identical columns", [a, b], n, f"Equal in all {n} records.", "Redundant inputs can leak a target.",
            "Check lineage and exclude any target copies.", "Retain one field for reporting only.",
            "Matching fields can represent different concepts.", "One fewer feature if a copy is excluded.")
    for item in profile["outliers"]:
        c = item["column"]
        # Binary levels can fall outside zero-width fences without being bad measurements.
        # Keep the raw diagnostic but never recommend clipping a label or binary flag.
        if c == target or df[c].nunique(dropna=True) <= 2:
            continue
        count = item["mad_outliers"] or item["iqr_outliers"]
        add("Extreme observations", [c], count,
            f"{item['mad_outliers']} robust flags and {item['iqr_outliers']} IQR flags. Count uses the first nonzero method.",
            "Extreme values can influence means and model fits.", "Check units and domain bounds before clipping.",
            "Use robust scaling.", "Clipping suppresses real rare events.", limitation="Statistical flags do not establish errors.")
    cons = profile["consistency"]
    for item in cons["mixed_type_columns"]:
        c = item["column"]
        add("Mixed data types", [c], df[c].count(), item["detail"], "Parsing may silently drop some values.",
            "Validate the intended type and quarantine parse failures.", "Retain the field as text.",
            "Converting identifiers can remove leading zeros.", limitation="Count covers all non-null records needing type review.")
    for item in cons["inconsistent_categorical_columns"]:
        c = item["column"]
        strings = df[c].dropna().astype(str)
        normalized = strings.str.strip().str.lower().str.split().str.join(" ")
        conflicts = strings.groupby(normalized).nunique()
        count = normalized.isin(conflicts[conflicts > 1].index).sum()
        add("Category variants", [c], count, f"{(conflicts > 1).sum()} labels have case or whitespace variants.",
            "Equivalent categories may be split across groups.", "Review a canonical mapping.",
            "Preserve raw labels alongside a normalized column.", "Case-sensitive identifiers may merge.")
    for key, name, why, action, alternative, risk in [
        ("near_constant_columns", "Dominant value", "Small subgroups can be overlooked.", "Review rare cases.", "Keep a flag.", "Rare events may disappear."),
        ("high_cardinality_columns", "High cardinality", "Encoding may create many sparse features.", "Group rare levels using training data.", "Exclude identifiers.", "Distinct groups may merge."),
        ("skewed_columns", "Skewed distribution", "A long tail can distort averages.", "Compare median and mean.", "Test a robust scaler.", "Transforms change the unit of measurement.")]:
        for item in cons[key]:
            c = item["column"]
            evidence = ", ".join(f"{k.replace('_',' ')} = {v}" for k, v in item.items() if k != "column")
            add(name, [c], df[c].count(), evidence, why, action, alternative, risk, severity="info",
                limitation="Column-level statistic. Count covers non-null observations used for review.")
    for pair in profile["correlation_matrix"]["high_correlations"]:
        cols = [pair["col_a"], pair["col_b"]]
        add("Strong correlation", cols, df[cols].dropna().shape[0], f"Pearson r = {pair['pearson_r']}.",
            "Related inputs can destabilize coefficients.", "Check source lineage.", "Consider regularization.",
            "Dropping one input can remove useful information.", limitation="Pairwise association cannot establish leakage.")
    if target:
        counts = df[target].value_counts()
        if 2 <= len(counts) <= 15 and counts.max() >= 1.5 * counts.min():
            add("Unequal class frequencies", [target], counts.sum(), f"Largest class {counts.max()}, smallest {counts.min()}.",
                "A majority class can dominate overall accuracy.", "Compare per-class recall in ML Diagnostics.",
                "Test class weighting within training folds.", "Weighting can change precision.",
                limitation="Only relevant if these values represent classes.")
    return items
