from tests.conftest import register_and_login
from tests.fixtures.datasets import (
    df_to_csv_bytes,
    make_binary_imbalanced_fairness_df,
    make_multiclass_imbalanced_df,
)


def test_binary_and_multiclass_imbalance_with_resampling_comparison(client):
    headers = register_and_login(client, "imbalance@example.com")

    # Binary imbalanced
    bin_df = make_binary_imbalanced_fairness_df(n=200)
    up_b = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("bin.csv", df_to_csv_bytes(bin_df), "text/csv")},
    )
    ds_b = up_b.json()["id"]
    imb_b = client.post(
        f"/api/v1/datasets/{ds_b}/imbalance-analysis",
        headers=headers,
        json={
            "target_column": "churn",
            "compare_resampling": True,
            "resampling_methods": ["class_weight", "random_oversampling", "smote", "smotenc"],
        },
    )
    assert imb_b.status_code == 200
    data_b = imb_b.json()["imbalance"]
    assert data_b["classification_type"] == "binary"
    assert data_b["is_imbalanced"] is True
    assert data_b["ratio"] >= 1.5
    assert len(data_b["resampling_comparison"]) >= 3
    # Verify validation split inside CV was untouched!
    for entry in data_b["resampling_comparison"]:
        if entry["status"] == "completed":
            assert sum(entry["fold1_validation_untouched"].values()) > 0
            if entry["method"] in {"random_oversampling", "smote", "smotenc"}:
                assert entry["fold1_train_after"] != entry["fold1_train_before"]

    # Multiclass imbalanced
    mc_df = make_multiclass_imbalanced_df(n=200)
    up_m = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("multi.csv", df_to_csv_bytes(mc_df), "text/csv")},
    )
    ds_m = up_m.json()["id"]
    imb_m = client.post(
        f"/api/v1/datasets/{ds_m}/imbalance-analysis",
        headers=headers,
        json={"target_column": "segment", "compare_resampling": False},
    )
    assert imb_m.status_code == 200
    data_m = imb_m.json()["imbalance"]
    assert data_m["classification_type"] == "multiclass"
    assert data_m["num_classes"] == 3
    assert data_m["is_imbalanced"] is True


def test_statistical_and_fairlearn_bias_analysis(client):
    headers = register_and_login(client, "fairness@example.com")
    df = make_binary_imbalanced_fairness_df(n=260)
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("fair.csv", df_to_csv_bytes(df), "text/csv")},
    )
    ds_id = up.json()["id"]

    # Without target -> representation, sampling, measurement bias still run; model fairness gracefully says target required
    f_no_target = client.post(
        f"/api/v1/datasets/{ds_id}/fairness-analysis",
        headers=headers,
        json={"sensitive_column": "sensitive_group"},
    )
    assert f_no_target.status_code == 200
    res_nt = f_no_target.json()["fairness"]
    assert res_nt["representation_bias"]["num_groups"] == 3
    assert "Group C" in res_nt["representation_bias"]["underrepresented_groups"]
    assert len(res_nt["measurement_bias"]["missingness_disparities"]) >= 1
    assert res_nt["model_fairness"]["status"] == "not_available"

    # With target -> full Fairlearn DPD, DPR, EOD, TPR diff, FPR diff, group rates
    f_full = client.post(
        f"/api/v1/datasets/{ds_id}/fairness-analysis",
        headers=headers,
        json={"sensitive_column": "sensitive_group", "target_column": "churn"},
    )
    assert f_full.status_code == 200
    mf = f_full.json()["fairness"]["model_fairness"]
    assert mf["status"] == "completed"
    assert mf["demographic_parity_difference"] is not None
    assert mf["equalized_odds_difference"] is not None
    assert mf["demographic_parity_ratio"] is not None
    assert len(mf["by_group"]) == 3
