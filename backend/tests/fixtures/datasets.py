from io import BytesIO
import json
import numpy as np
import pandas as pd


def make_binary_imbalanced_fairness_df(n: int = 240, seed: int = 42) -> pd.DataFrame:
    """Synthetic dataset with missing numeric, missing categorical, duplicates, outliers,
    binary imbalanced classes, categorical features, and sensitive group attributes."""
    rng = np.random.default_rng(seed)
    groups = rng.choice(["Group A", "Group B", "Group C"], size=n, p=[0.55, 0.35, 0.10])
    cities = rng.choice(["Delhi", "Mumbai", "Jaipur", "delhi ", "Agra"], size=n)
    plans = rng.choice(["Basic", "Plus", "Premium"], size=n, p=[0.45, 0.35, 0.20])
    age = rng.integers(19, 72, size=n).astype(float)
    spend = rng.normal(1500, 450, size=n)
    tenure = rng.integers(1, 60, size=n).astype(float)

    # Inject outliers
    spend[0] = 28500.0
    spend[1] = -1200.0
    spend[2] = 24900.0

    # Inject missing numerical & categorical values (higher missingness in Group C for measurement bias check)
    age[rng.random(n) < 0.08] = np.nan
    spend[rng.random(n) < 0.06] = np.nan
    city_arr = cities.astype(object)
    city_arr[rng.random(n) < 0.07] = None
    for i in range(n):
        if groups[i] == "Group C" and rng.random() < 0.35:
            tenure[i] = np.nan

    # Imbalanced target (~16% minority class 1)
    logits = -2.2 + 0.03 * np.nan_to_num(age, nan=40.0) - 0.0012 * np.nan_to_num(spend, nan=1500.0) - 0.035 * np.nan_to_num(tenure, nan=24.0)
    logits += np.where(groups == "Group B", 0.5, 0.0)
    probs = 1.0 / (1.0 + np.exp(-logits))
    target = (rng.random(n) < probs).astype(int)

    df = pd.DataFrame(
        {
            "customer_age": age,
            "monthly_spend": np.round(spend, 2),
            "tenure_months": tenure,
            "city": city_arr,
            "plan": plans,
            "sensitive_group": groups,
            "constant_flag": ["active"] * n,
            "churn": target,
        }
    )
    # Inject exact duplicate rows
    df = pd.concat([df, df.iloc[:8]], ignore_index=True)
    return df


def make_multiclass_imbalanced_df(n: int = 220, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    f1 = rng.normal(0, 1, size=n)
    f2 = rng.normal(2, 1.5, size=n)
    f3 = rng.choice(["low", "med", "high"], size=n)
    labels = rng.choice(["Tier_A", "Tier_B", "Tier_C"], size=n, p=[0.68, 0.24, 0.08])
    # Add signal so classifier learns patterns
    f1[labels == "Tier_B"] += 1.4
    f2[labels == "Tier_C"] += 2.6
    f1[rng.random(n) < 0.05] = np.nan
    return pd.DataFrame({"num_a": np.round(f1, 4), "num_b": np.round(f2, 4), "tier_cat": f3, "segment": labels})


def make_regression_df(n: int = 200, seed: int = 11) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    x1 = rng.uniform(10, 100, size=n)
    x2 = rng.normal(50, 12, size=n)
    cat = rng.choice(["north", "south", "east"], size=n)
    cat_bonus = np.where(cat == "north", 25.0, np.where(cat == "south", 10.0, 0.0))
    y = 3.2 * x1 + 1.5 * x2 + cat_bonus + rng.normal(0, 14, size=n)
    x1[rng.random(n) < 0.05] = np.nan
    return pd.DataFrame({"area_sqft": np.round(x1, 2), "age_years": np.round(x2, 2), "region": cat, "price_k": np.round(y, 2)})


def make_unsupervised_df(n: int = 100, seed: int = 19) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "metric_x": np.round(rng.normal(100, 15, size=n), 3),
            "metric_y": np.round(rng.exponential(20, size=n), 3),
            "category_z": rng.choice(["alpha", "beta", "gamma"], size=n),
            "empty_col": [np.nan] * n,
        }
    )


def make_high_dimensional_df(n: int = 120, n_features: int = 60, seed: int = 23) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    X = rng.normal(0, 1, size=(n, n_features))
    data = {f"feat_{i}": np.round(X[:, i], 4) for i in range(n_features)}
    # Make last 5 features zero variance
    for i in range(n_features - 5, n_features):
        data[f"feat_{i}"] = np.zeros(n)
    data["target"] = ((X[:, 0] + 0.8 * X[:, 1] + rng.normal(0, 0.4, size=n)) > 0).astype(int)
    return pd.DataFrame(data)


def make_small_df() -> pd.DataFrame:
    return pd.DataFrame({"a": [1, 2, 3, 4], "b": ["x", "y", "x", "y"], "target": [0, 1, 0, 1]})


def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def df_to_xlsx_bytes(df: pd.DataFrame) -> bytes:
    buf = BytesIO()
    df.to_excel(buf, index=False, engine="openpyxl")
    return buf.getvalue()


def df_to_json_bytes(df: pd.DataFrame) -> bytes:
    return json.dumps({"data": df.where(df.notna(), None).to_dict(orient="records")}).encode("utf-8")
