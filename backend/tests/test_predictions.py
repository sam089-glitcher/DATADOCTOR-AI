from tests.conftest import register_and_login
from app.models.entities import ModelExperiment
from app.core.database import SessionLocal


def test_prediction_ingestion(client):
    h = register_and_login(client,"predict@example.com")
    other = register_and_login(client,"predict-other@example.com")
    ds = client.post("/api/v1/datasets/upload",headers=h,files={"file":("x.csv",b"x,y\n1,0\n2,1\n")}).json()
    with SessionLocal() as db:
        model = ModelExperiment(dataset_id=ds["id"],version_id=ds["active_version_id"],task_type="classification",
                                model_name="fixture",target_column="y")
        db.add(model)
        db.commit()
        url = "/api/v1/models/"+model.id+"/predictions"
    body = {"batch":"base","predictions":[.2,.8]*20,"features":{"x":[1]*40}}
    assert client.post(url,headers=other,json=body).status_code == 404
    assert client.post(url,headers=h,json=body).json()["accepted"] == 40
    assert client.post(url,headers=h,json=body).json()["duplicate"]
    body.update(labels=[0,1]*20,features={"x":[3]*40})
    assert client.post(url,headers=h,json=body).status_code == 409
    body.update(batch="new")
    assert client.post(url,headers=h,json=body).is_success
    new, old = client.get(url,headers=h).json()["items"]
    assert old["performance"] is None and new["performance"]["accuracy"] == 1
    assert new["feature_distances"]["x"] == 2 and new["prediction_distance"] == 0
    assert len(new["performance"]["calibration"]) == 2
    assert client.post(url,headers=h,json={**body,"predictions":[1]}).status_code == 422

def test_regression_ground_truth_and_ingestion_bounds(client):
    headers = register_and_login(client, "monitor-regression@example.com")
    ds = client.post("/api/v1/datasets/upload", headers=headers,
                     files={"file": ("train.csv", b"x,y\n1,10\n2,20\n")}).json()
    with SessionLocal() as db:
        model = ModelExperiment(dataset_id=ds["id"], version_id=ds["active_version_id"],
                                task_type="regression", model_name="Ridge", target_column="y")
        db.add(model)
        db.commit()
        url = f"/api/v1/models/{model.id}/predictions"

    body = {"batch": "first", "predictions": [-5, 10] * 15}
    for bad in ({"predictions": [1] * 29}, {"predictions": [1] * 1001}, {"labels": [1] * 31},
                {"features": {"y": [2] * 30}}, {"features": {"unknown": [2] * 30}}):
        assert client.post(url, headers=headers, json={**body, **bad}).status_code == 422
    assert client.post(url, headers=headers, json=body).is_success
    body.update(batch="second", predictions=[-3, 12] * 15, labels=[-5, 10] * 15)
    assert client.post(url, headers=headers, json=body).is_success
    second, first = client.get(url, headers=headers).json()["items"]
    assert first["performance"] is None
    assert second["performance"] == {"mae": 2, "rmse": 2}
    assert abs(second["prediction_distance"] - 2) < 1e-8
