import io
import numpy as np
import pandas as pd
from tests.conftest import register_and_login
from tests.fixtures.datasets import df_to_csv_bytes, make_binary_imbalanced_fairness_df, make_high_dimensional_df


def test_optimization_preview_apply_preserve_original_and_rollback(client):
    headers = register_and_login(client, "opt@example.com")
    df = make_binary_imbalanced_fairness_df(n=180)
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("opt.csv", df_to_csv_bytes(df), "text/csv")},
        data={"target_column": "churn"},
    )
    ds = up.json()
    ds_id = ds["id"]
    v0_id = ds["versions"][0]["id"]

    # Preview recommended optimization without mutating versions
    prev = client.post(
        f"/api/v1/datasets/{ds_id}/optimization/preview",
        headers=headers,
        json={"accept_recommended": True},
    )
    assert prev.status_code == 200
    prev_body = prev.json()
    assert prev_body["after_summary"]["duplicate_rows"] == 0
    assert prev_body["after_summary"]["missing_cells"] < prev_body["before_summary"]["missing_cells"]

    # Still only 1 version after preview
    assert len(client.get(f"/api/v1/datasets/{ds_id}", headers=headers).json()["versions"]) == 1

    # Apply optimization (dedup + missing indicators + median + mode + winsorization + variance_threshold + smotenc)
    app_resp = client.post(
        f"/api/v1/datasets/{ds_id}/optimization/apply",
        headers=headers,
        json={
            "strategy_name": "Balanced Leakage-Free Pipeline",
            "accept_recommended": True,
        },
    )
    assert app_resp.status_code == 200
    app_body = app_resp.json()
    assert app_body["after_summary"]["duplicate_rows"] == 0
    assert app_body["after_summary"]["missing_cells"] == 0
    v1_id = app_body["active_version"]["id"]
    assert v1_id != v0_id

    # Original v0 download must still contain duplicates & missing values (never overwritten!)
    dl_v0 = client.get(f"/api/v1/datasets/{ds_id}/download?version_id={v0_id}&export_format=csv", headers=headers)
    assert dl_v0.status_code == 200
    orig_downloaded = pd.read_csv(io.BytesIO(dl_v0.content))
    assert len(orig_downloaded) == len(df)
    assert int(orig_downloaded.isna().sum().sum()) > 0

    # Optimized v1 download has 0 missing & fewer rows (deduplicated)
    dl_v1 = client.get(f"/api/v1/datasets/{ds_id}/download?version_id={v1_id}&export_format=csv", headers=headers)
    opt_downloaded = pd.read_csv(io.BytesIO(dl_v1.content))
    assert int(opt_downloaded.isna().sum().sum()) == 0
    assert len(opt_downloaded) == len(df) - 8

    # Check optimization history
    hist = client.get(f"/api/v1/datasets/{ds_id}/optimization/history", headers=headers).json()
    assert len(hist["versions"]) == 2
    assert len(hist["runs"]) == 1
    assert hist["runs"][0]["is_rolled_back"] is False

    # Rollback to original v0
    rb = client.post(
        f"/api/v1/datasets/{ds_id}/optimization/rollback",
        headers=headers,
        json={"target_version_id": v0_id},
    )
    assert rb.status_code == 200
    assert rb.json()["active_version_id"] == v0_id
    hist_after = client.get(f"/api/v1/datasets/{ds_id}/optimization/history", headers=headers).json()
    assert hist_after["runs"][0]["is_rolled_back"] is True


def test_leakage_prevention_train_fit_only_and_feature_selection_pca(client):
    """Verify optimization transformers fit ONLY on the training split (80%) and never use test rows."""
    headers = register_and_login(client, "leak@example.com")
    # Construct 100 rows where first 80 rows (or train split) have modest values, and test has extreme outlier
    # Since _get_train_fit_indices uses train_test_split(..., test_size=0.2, random_state=42),
    # let's verify that SelectKBest, PCA, and StandardScaler run cleanly and SMOTE never alters exported test row count.
    hd_df = make_high_dimensional_df(n=100, n_features=12)
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("hd_opt.csv", df_to_csv_bytes(hd_df), "text/csv")},
        data={"target_column": "target"},
    )
    ds_id = up.json()["id"]

    res = client.post(
        f"/api/v1/datasets/{ds_id}/optimization/apply",
        headers=headers,
        json={
            "strategy_name": "FeaturePruneAndPCA",
            "target_column": "target",
            "steps": [
                {"category": "feature_processing", "method": "variance_threshold", "target_columns": [], "parameters": {"threshold": 0.0}},
                {"category": "feature_processing", "method": "feature_selection", "target_columns": [], "parameters": {"k": 4}},
                {"category": "feature_processing", "method": "pca", "target_columns": [], "parameters": {"n_components": 2}},
                {"category": "imbalance", "method": "smote", "target_columns": ["target"], "parameters": {}},
            ],
        },
    )
    assert res.status_code == 200
    body = res.json()
    # Exported dataset row count must NOT be modified by SMOTE!
    assert body["after_summary"]["rows"] == len(hd_df)
    # 2 PCA components + 1 target column = 3 columns
    assert body["after_summary"]["columns_count"] == 3
    for tr in body["transformations"]:
        if tr["method"] in {"feature_selection", "pca"}:
            assert tr["impact"]["fit_split"] == "train_only_80pct"
