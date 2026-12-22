import numpy as np
import pandas as pd
import pytest
from app.services.partitions import Partitions, partition_key
from tests.conftest import register_and_login


@pytest.mark.parametrize("mode", ["group", "time"])
def test_entity_and_time_separation(client, mode):
    n = 180
    dates = pd.date_range("2024-01-01", periods=60).repeat(3)
    df = pd.DataFrame({"key": dates.astype(str), "x": np.arange(n), "target": np.arange(n) * 2})
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    X = df[["key", "x"]].copy()
    y = df.target.to_numpy()
    key = partition_key(X, mode, "key")
    cv = Partitions(mode, key, False, 3, 42)
    dev, test = cv.holdout(X, y, .2)
    train, val = cv.holdout(X.iloc[dev], y[dev], .25)
    pairs = [(dev, test), (dev[train], dev[val])]
    for a, b in cv.split(X.iloc[dev], y[dev]):
        pairs.append((dev[a], dev[b]))
    for left, right in pairs:
        assert set(key.iloc[left]).isdisjoint(key.iloc[right])
        if mode == "time":
            assert key.iloc[left].max() < key.iloc[right].min()
    assert "key" not in X
    headers = register_and_login(client, mode + "@example.com")
    upload = client.post("/api/v1/datasets/upload", headers=headers,
                         files={"file": ("groups.csv", df.to_csv(index=False).encode(), "text/csv")})
    base = "/api/v1/datasets/" + upload.json()["id"]
    body = dict(target_column="target", task_type="regression", models=["ridge"],
                cv_folds=3, split_strategy=mode, split_column="key", run_async=False, hyperparameter_tuning=True)
    for invalid in [{"split_column": "target"}, {"split_column": "unknown"}, {"hyperparameters": {"n_estimators": 1000000}}]:
        assert client.post(base + "/models/train", headers=headers, json={**body, **invalid}).status_code == 422
    response = client.post(base + "/models/train", headers=headers, json=body)
    assert response.json()["status"] == "completed", response.text
    experiment = client.get(base + "/models", headers=headers).json()[0]
    assert experiment["split_info"]["strategy"] == mode
    assert experiment["split_info"]["feature_count"] == 1
    assert experiment["cv_mean"] > .9
    assert experiment["test_score"] > .9
