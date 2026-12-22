from tests.conftest import register_and_login


def test_measured_report(client):
    h=register_and_login(client,"executive@example.com")
    other=register_and_login(client,"foreign-exec@example.com")
    ds=client.post("/api/v1/datasets/upload",headers=h,files={"file":("x.csv",b"x,y\n1,ok\n2,no\n3,ok\n")}).json()
    path="/api/v1/executive"
    overview=client.get(path,headers=h).json()
    assert overview["datasets"]==1 and overview["pass_rate"] is None and overview["mean_resolution_hours"] is None
    assert client.get(path,headers=other).json()["datasets"]==0
    m={"dataset":ds["id"],"version":ds["active_version_id"],"column":"x","operation":"mean",
       "comparison":"at_most","threshold":2}
    assert client.post(path+"/metric",headers=other,json=m).status_code==404
    result=client.post(path+"/metric",headers=h,json=m).json()
    assert result["passed"] and result["value"]==2
    assert client.post(path+"/metric",headers=h,json={**m,"operation":"eval"}).status_code==422
