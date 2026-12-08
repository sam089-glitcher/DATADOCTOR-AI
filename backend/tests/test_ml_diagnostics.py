import time
from tests.conftest import register_and_login
from tests.fixtures.datasets import (
    df_to_csv_bytes,
    make_binary_imbalanced_fairness_df,
    make_high_dimensional_df,
    make_regression_df,
)


def _poll_job(client, headers, job_id: str, timeout: float = 45.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        res = client.get(f"/api/v1/jobs/{job_id}/status", headers=headers)
        assert res.status_code == 200
        data = res.json()
        if data["status"] in {"completed", "failed"}:
            return data
        time.sleep(0.3)
    raise AssertionError(f"Job {job_id} did not finish within {timeout}s")


def test_classification_diagnostics_background_job_and_models(client):
    headers = register_and_login(client, "ml_clf@example.com")
    df = make_binary_imbalanced_fairness_df(n=200)
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("clf.csv", df_to_csv_bytes(df), "text/csv")},
    )
    ds_id = up.json()["id"]

    # Launch async baseline training job
    job_resp = client.post(
        f"/api/v1/datasets/{ds_id}/train-baseline",
        headers=headers,
        json={"target_column": "churn", "task_type": "classification", "cv_folds": 3, "run_async": True},
    )
    assert job_resp.status_code == 200
    job_id = job_resp.json()["job_id"]
    final = _poll_job(client, headers, job_id)
    assert final["status"] == "completed", final.get("error_message")

    diag = client.get(f"/api/v1/datasets/{ds_id}/diagnostics", headers=headers)
    assert diag.status_code == 200
    exps = diag.json()["experiments"]
    assert len(exps) >= 4
    model_names = {e["model_name"] for e in exps}
    assert {"logistic_regression", "decision_tree", "random_forest", "gradient_boosting"}.issubset(model_names)
    assert "xgboost" in model_names

    first_id = exps[0]["id"]
    detail = client.get(f"/api/v1/models/{first_id}/metrics", headers=headers)
    assert detail.status_code == 200
    d_body = detail.json()
    assert len(d_body["learning_curve"]) >= 3
    assert d_body["confusion_matrix"] is not None
    assert d_body["diagnosis"] in {"high_bias", "high_variance", "mixed_bias_variance", "balanced_fit"}


def test_regression_and_high_dimensional_training(client):
    headers = register_and_login(client, "ml_reg@example.com")
    reg_df = make_regression_df(n=160)
    up_r = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("reg.csv", df_to_csv_bytes(reg_df), "text/csv")},
    )
    ds_r = up_r.json()["id"]

    tr = client.post(
        f"/api/v1/datasets/{ds_r}/train-baseline",
        headers=headers,
        json={"target_column": "price_k", "task_type": "regression", "cv_folds": 3, "run_async": False},
    )
    assert tr.status_code == 200
    assert tr.json()["status"] == "completed", tr.json().get("error_message")

    models = client.get(f"/api/v1/datasets/{ds_r}/models", headers=headers).json()
    names = {m["model_name"] for m in models}
    assert {"linear_regression", "ridge", "lasso", "decision_tree_regressor", "random_forest_regressor", "gradient_boosting_regressor"}.issubset(names)
    assert "r2" in models[0]["test_metrics"]
    assert "rmse" in models[0]["test_metrics"]

    # High-dimensional dataset
    hd_df = make_high_dimensional_df(n=120, n_features=50)
    up_h = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("hd.csv", df_to_csv_bytes(hd_df), "text/csv")},
    )
    ds_h = up_h.json()["id"]
    tr_h = client.post(
        f"/api/v1/datasets/{ds_h}/models/train",
        headers=headers,
        json={"target_column": "target", "models": ["logistic_regression", "random_forest"], "cv_folds": 3, "run_async": False},
    )
    assert tr_h.status_code == 200
    assert tr_h.json()["status"] == "completed"
