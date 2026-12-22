from app.core.database import SessionLocal
from app.models.entities import Dataset


def test_demo(client):
    with SessionLocal() as db:
        count = db.query(Dataset).count()
        baseline, fault, restored = client.get("/api/v1/demo").json()
        assert db.query(Dataset).count() == count
    assert fault["missing"] == fault["checks"][0]["failures"] == 45
    assert fault["advice"] and fault["mae"] > baseline["mae"]
    assert fault["changes"] and baseline["quality"] == restored["quality"] and not restored["changes"]
