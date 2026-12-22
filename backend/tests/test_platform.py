from app.core.config import settings
from app.core.database import SessionLocal
from app.models.accounts import AccountControl
from app.models.operations import OperatorEvent
from app.models.entities import utcnow
from tests.conftest import register_and_login


def test_platform(client,monkeypatch):
    user=register_and_login(client,"customer@example.com")
    h=register_and_login(client,"platform@example.com")
    url="/api/v1/platform"
    uid=client.get("/api/v1/workspaces",headers=h).json()["active"]
    assert client.get(url,headers=user).status_code==403
    monkeypatch.setattr(settings,"platform_operators",[uid])
    assert client.get(url,headers=h).status_code==403
    with SessionLocal() as db:
        db.add(AccountControl(user_id=uid,verified_at=utcnow()))
        db.commit()
    client.post("/api/v1/datasets/upload",headers=user,files={"file":("private.csv",b"id,note\n1,confidential\n")})
    client.post("/api/v1/subscription/request",headers=user,json={"plan":"business"})
    res=client.get(url,headers=h)
    assert res.is_success and all(s not in res.text for s in ["customer@example","private.csv","confidential"])
    key=res.json()["pending"][0]["id"]
    path=url+"/requests/"+key
    assert client.post(path,headers=h,json={"password":"bad","approve":True}).status_code==403
    review={"password":"StrongPass123!","approve":True}
    assert client.post(path,headers=h,json=review).is_success
    assert client.post(path,headers=h,json=review).status_code==409
    assert client.get("/api/v1/subscription",headers=user).json()["plan"]=="business"
    with SessionLocal() as db:
        assert db.query(OperatorEvent).filter_by(actor_id=uid,action="grant requested plan").count()==1
