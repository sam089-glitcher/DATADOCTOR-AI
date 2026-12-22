from tests.conftest import preview_and_apply
from tests.conftest import register_and_login
from tests.fixtures.datasets import df_to_csv_bytes, make_binary_imbalanced_fairness_df


def test_comparison_reports_and_ai_assistant(client):
    headers = register_and_login(client, "reports@example.com")
    df = make_binary_imbalanced_fairness_df(n=200)
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("cmp.csv", df_to_csv_bytes(df), "text/csv")},
        data={"target_column": "churn", "sensitive_column": "sensitive_group"},
    )
    ds_id = up.json()["id"]

    # 1. Baseline models
    b = client.post(
        f"/api/v1/datasets/{ds_id}/train-baseline",
        headers=headers,
        json={"target_column": "churn", "models": ["logistic_regression", "random_forest"], "cv_folds": 3, "run_async": False},
    )
    assert b.status_code == 200

    # 2. Imbalance + Fairness
    client.post(f"/api/v1/datasets/{ds_id}/imbalance-analysis", headers=headers, json={"target_column": "churn"})
    client.post(
        f"/api/v1/datasets/{ds_id}/fairness-analysis",
        headers=headers,
        json={"sensitive_column": "sensitive_group", "target_column": "churn"},
    )

    # 3. Optimization + Optimized model
    opt = preview_and_apply(client, ds_id,
        headers=headers,
        json={"strategy_name": "FullClean", "accept_recommended": True},
    )
    assert opt.status_code == 200
    v1_id = opt.json()["active_version"]["id"]

    m_opt = client.post(
        f"/api/v1/datasets/{ds_id}/models/train",
        headers=headers,
        json={
            "version_id": v1_id,
            "target_column": "churn",
            "models": ["random_forest", "gradient_boosting"],
            "imbalance_method": "class_weight",
            "hyperparameter_tuning": True,
            "cv_folds": 3,
            "run_async": False,
        },
    )
    assert m_opt.status_code == 200

    # 4. Comparison endpoint
    cmp = client.get(f"/api/v1/datasets/{ds_id}/comparison", headers=headers)
    assert cmp.status_code == 200
    cmp_body = cmp.json()
    assert len(cmp_body["dataset_comparison"]["metrics"]) == 6
    assert cmp_body["model_comparison"]["baseline_model"] is not None
    assert cmp_body["model_comparison"]["optimized_model"] is not None
    assert len(cmp_body["model_comparison"]["metrics"]) >= 6

    # 5. AI Explanation Assistant (deterministic offline, no API key required)
    ai = client.post(
        f"/api/v1/datasets/{ds_id}/assistant/explain",
        headers=headers,
        json={"focus_area": "overall", "question": "Why is the dataset imbalanced and how do we verify fixes?"},
    )
    assert ai.status_code == 200
    ai_body = ai.json()
    assert ai_body["provider"] == "deterministic_rule_engine"
    assert len(ai_body["findings"]) >= 2
    assert "ratio" in ai_body["summary"].lower() or "imbalance" in ai_body["summary"].lower()

    # 6. Reports generation & download in PDF, CSV, XLSX, JSON
    for rtype, rfmt in [
        ("profiling", "json"),
        ("quality", "pdf"),
        ("imbalance", "csv"),
        ("fairness", "xlsx"),
        ("diagnostics", "pdf"),
        ("optimization", "json"),
        ("comparison", "pdf"),
    ]:
        gen = client.post(
            f"/api/v1/datasets/{ds_id}/reports",
            headers=headers,
            json={"report_type": rtype, "report_format": rfmt},
        )
        assert gen.status_code == 201, f"Failed report {rtype}/{rfmt}: {gen.text}"
        rep_id = gen.json()["id"]
        dl = client.get(f"/api/v1/reports/{rep_id}/download", headers=headers)
        assert dl.status_code == 200
        assert len(dl.content) > 50
        if rfmt == "pdf":
            assert dl.content.startswith(b"%PDF")
