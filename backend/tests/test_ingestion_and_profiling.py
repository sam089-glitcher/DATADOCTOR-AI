from tests.conftest import register_and_login
from tests.fixtures.datasets import (
    df_to_csv_bytes,
    df_to_json_bytes,
    df_to_xlsx_bytes,
    make_binary_imbalanced_fairness_df,
    make_unsupervised_df,
)


def test_upload_formats_duplicate_hash_and_invalid_files(client):
    headers = register_and_login(client, "ingest@example.com")
    df = make_binary_imbalanced_fairness_df(n=80)

    # 1. CSV upload
    csv_bytes = df_to_csv_bytes(df)
    r_csv = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("churn.csv", csv_bytes, "text/csv")},
        data={"target_column": "churn", "sensitive_column": "sensitive_group"},
    )
    assert r_csv.status_code == 201
    ds_csv = r_csv.json()
    assert ds_csv["row_count"] == len(df)
    assert ds_csv["column_count"] == len(df.columns)
    assert ds_csv["duplicate_of_dataset_id"] is None

    # Duplicate hash detection on second identical upload
    r_dup = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("churn_copy.csv", csv_bytes, "text/csv")},
    )
    assert r_dup.status_code == 201
    assert r_dup.json()["duplicate_of_dataset_id"] == ds_csv["id"]

    # 2. XLSX upload
    r_xlsx = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={
            "file": (
                "churn.xlsx",
                df_to_xlsx_bytes(df),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert r_xlsx.status_code == 201
    assert r_xlsx.json()["file_format"] == "xlsx"

    # 3. JSON upload (unsupervised)
    unsup_df = make_unsupervised_df(60)
    r_json = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("unsup.json", df_to_json_bytes(unsup_df), "application/json")},
    )
    assert r_json.status_code == 201
    assert r_json.json()["file_format"] == "json"
    assert r_json.json()["default_target_column"] is None

    # 4. Reject invalid extension, empty file, executable bytes, malformed JSON
    bad_ext = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("script.py", b"print(1)", "text/x-python")},
    )
    assert bad_ext.status_code == 415

    empty_csv = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert empty_csv.status_code == 400

    exe_disguised = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("evil.csv", b"MZ\x90\x00\x03\x00", "text/csv")},
    )
    assert exe_disguised.status_code == 400

    bad_json = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("broken.json", b"{not valid json", "application/json")},
    )
    assert bad_json.status_code == 400


def test_preview_pagination_and_profiling_quality_metrics(client):
    headers = register_and_login(client, "profiler@example.com")
    df = make_binary_imbalanced_fairness_df(n=120)
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("quality.csv", df_to_csv_bytes(df), "text/csv")},
    )
    assert up.status_code == 201
    ds_id = up.json()["id"]

    # Paginated preview
    prev = client.get(f"/api/v1/datasets/{ds_id}/preview?page=2&page_size=20", headers=headers)
    assert prev.status_code == 200
    prev_body = prev.json()
    assert prev_body["page"] == 2
    assert len(prev_body["rows"]) == 20
    assert prev_body["total_rows"] == len(df)

    # Full quality & profiling analysis
    q = client.post(f"/api/v1/datasets/{ds_id}/quality-analysis", json={}, headers=headers)
    assert q.status_code == 200
    q_body = q.json()
    quality = q_body["quality"]
    assert quality["duplicate_rows"] == 8
    assert quality["missing_cells"] > 0
    assert len(quality["outliers"]) >= 1
    assert "constant_flag" in quality["consistency"]["constant_columns"]
    assert "city" in [c["column"] for c in quality["consistency"]["inconsistent_categorical_columns"]]
    assert 0 <= q_body["health_score"] <= 100
    assert len(q_body["health_score_breakdown"]["components"]) == 5

    # Unsupervised dataset profiling (no target column)
    unsup = make_unsupervised_df(60)
    up_u = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("unsup.csv", df_to_csv_bytes(unsup), "text/csv")},
    )
    u_id = up_u.json()["id"]
    prof_u = client.get(f"/api/v1/datasets/{u_id}/profile", headers=headers)
    assert prof_u.status_code == 200
    assert "empty_col" in prof_u.json()["profile"]["empty_columns"]
