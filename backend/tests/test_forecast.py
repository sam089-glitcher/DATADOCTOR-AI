from datetime import timedelta
from types import SimpleNamespace
from app.models.entities import utcnow
from app.services.forecast import forecast
from tests.test_observations import measurement


def test_forecast_gates_and_holdout():
    start=utcnow()-timedelta(days=35)
    scans=[]
    for i in range(30):
        s=measurement()
        s["rows"]=100+i
        scans.append(SimpleNamespace(created_at=start+timedelta(days=i),status="success",summary=s,rules=[],changes=[]))
    assert "24" in forecast(scans[:23])["reason"]
    result=forecast(scans)
    assert len(result["metrics"]) == 5
    rows=result["metrics"]["rows"]
    assert abs(rows["next"]-130)<1e-6 and rows["mae"] < rows["baseline_mae"]
    assert rows["lower"] <= rows["next"] <= rows["upper"]
    scans[-1].created_at+=timedelta(days=1)
    assert "spacing" in forecast(scans)["reason"]
    scans[-1].status="failed"
    assert "failed" in forecast(scans)["reason"]
