"""Independent, deterministic product acceptance fixtures. No customer dataset required."""
from datetime import timedelta
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
from app.services.loader import parse_tabular_bytes
from app.services.profiling import profile_dataset
from app.services.observations import check, compare, summarize
from app.services.prescriptions import prescribe
from app.services.readiness import assess
from app.services.fairness import _analyze_label_bias
from app.services.model_diagnostics import _compute_classification_metrics, _compute_regression_metrics
from app.models.entities import utcnow
from app.models.billing import Subscription
from app.core.database import SessionLocal
from tests.conftest import register_and_login
from tests.audit_data import fixtures


def measure(df):
    rows = [tuple(str(v) if pd.notna(v) else None for v in row)
            for row in df.itertuples(index=False,name=None)]
    schema = {k:{"type":"numeric" if pd.api.types.is_numeric_dtype(df[k]) else "text"} for k in df}
    return summarize(schema,list(df),rows,len(df),[])


def violations(d, kind, column, **kw):
    return check(dict(kind=kind,column=column,**kw),
                 {k:[None if pd.isna(v) else str(v) for v in d[k]] for k in d},len(d))


def test_nine_business_fixtures():
    for name, before, after in fixtures():
        for injected, original in enumerate([before,after]):
            d = parse_tabular_bytes(original.to_csv(index=False).encode(),name+".csv","text/csv")[0]
            p = profile_dataset(d)
            assert p["missing_cells"] == (4*injected if name=="orders" else 0)
            assert p["duplicate_rows"] == (2*injected if name=="orders" else 0)
            if name=="orders":
                assert violations(d,"unique","order_id")==2*injected
                issues=prescribe(d,p,None)
                assert [x["affected_records"] for x in issues if x["issue"]=="Repeated rows"] == ([2] if injected else [])
            elif name=="inventory":
                assert bool(p["consistency"]["mixed_type_columns"])==bool(injected)
                assert violations(d,"min","units",limit=0)==2*injected
            elif name=="crm":
                assert violations(d,"allowed","segment",allowed=["new","returning"])==2*injected
            elif name=="logistics":
                assert violations(d,"date_before","dispatched",other="delivered")==2*injected
            elif name=="attendance":
                assert violations(d,"less_equal","worked",other="scheduled")==3*injected
            elif name=="manufacturing":
                assert ("line" in p["consistency"]["constant_columns"])==bool(injected)
                assert p["columns"][1]["outliers"]==injected
            elif name=="reconciliation":
                assert violations(d,"less_equal","settled",other="invoiced")==injected
            elif name=="classification":
                advice = prescribe(d,p,"churn")
                assert not any(x["issue"]=="Extreme observations" and "churn" in x["columns"] for x in advice)
                assert any(x["issue"]=="Unequal class frequencies" for x in advice)==bool(injected)
                states=assess(d,"classification","churn")["checks"]
                assert next(c["status"] for c in states if c["name"]=="Class support")==("warning" if injected else "pass")
            else:
                findings=compare(measure(d),measure(before),.20)
                assert sum(f["metric"]=="Schema change" for f in findings)==2*injected
                states=assess(d,"forecasting",d.columns[1],"day")["checks"]
                assert next(c["status"] for c in states if c["name"]=="Temporal ordering")==("warning" if injected else "pass")
                aligned = d.rename(columns={"count":"orders"})
                changes=compare(measure(aligned),measure(before),.20)
                drift=[f["after"] for f in changes if "Wasserstein" in f["metric"]]
                assert drift==([round(40/49.5,5)] if injected else [])


def test_independent_statistics():
    x=list(range(1,21))
    df=pd.DataFrame(dict(x=x,y=[50-2*a for a in x],constant=[4]*20))
    p=profile_dataset(df)
    # Completeness, uniqueness, robust stability and structure are 100. One constant of 3.
    assert p["quality_score"]==round(100-.20*3.5*5/3,1)
    assert p["correlation_matrix"]["matrix"][0][1:]==[-1,None]
    assert profile_dataset(pd.DataFrame({"x":[1]*19+[90]}))["columns"][0]["outliers"]==1
    base=measure(pd.DataFrame(dict(values=x)))
    current=measure(pd.DataFrame(dict(values=[None]*4+x[4:])))
    assert "Missing" in [c["metric"] for c in compare(current,base,.2)]
    clf=SimpleNamespace(predict=lambda x:np.array([0,0,1,1,1,1]))
    m,cm=_compute_classification_metrics(clf,df.iloc[:6],np.array([0,1,1,1,0,1]),["no","yes"],True)
    assert cm["matrix"]==[[1,1],[1,3]]
    assert m["accuracy"]==pytest.approx(4/6,abs=.0001)
    assert m["balanced_accuracy"]==.625
    reg=SimpleNamespace(predict=lambda x:np.array([2.,4.,6.]))
    m=_compute_regression_metrics(reg,df.iloc[:3],np.array([0.,5.,6.]))
    assert m["mae"]==1 and m["rmse"]==pytest.approx((5/3)**.5,abs=.0001)
    fairness=_analyze_label_bias(pd.DataFrame(dict(group=["A"]*10+["B"]*10,
                               outcome=[1]*6+[0]*4+[1]*3+[0]*7)),"group","outcome")
    assert [v["distribution"]["1"] for v in fairness["group_label_distributions"].values()]==[60,30]


def test_orders_and_workspace_progress(client):
    url="/api/v1/"
    a,b,c=client.get(url+"demo/orders").json()
    assert a["incident"] is None and a["quality"]==c["quality"]==100
    assert b["incident"]["status"]=="Open" and c["incident"]["status"]=="Resolved"
    assert [r["failures"] for r in b["checks"]]==[48,8]
    assert b["duplicates"]==8 and b["rows"]==248 and c["rows"]==240
    h=register_and_login(client,"setup@example.com")
    other=register_and_login(client,"other-setup@example.com")
    def progress(headers):
        return client.get(url+"monitoring/summary",headers=headers).json()["progress"]
    assert not any(progress(h).values())
    d=client.post(url+"datasets/upload",headers=h,files={"file":("test.csv",b"x,y\n1,2\n2,4\n")}).json()
    assert progress(h)["diagnosed"] and not progress(h)["report"]
    assert client.post(url+"datasets/"+d["id"]+"/reports",headers=h,
                       json={"report_type":"quality","report_format":"json"}).is_success
    assert progress(h)["report"] and not any(progress(other).values())
    sub=client.get(url+"subscription",headers=h).json()
    with SessionLocal() as db:
        db.get(Subscription,sub["id"]).ends=utcnow()-timedelta(days=1)
        db.commit()
    assert client.get(url+"subscription",headers=h).json()["status"]=="expired"
    assert client.post(url+"datasets/upload",headers=h,files={"file":("new.csv",b"x\n1\n")}).status_code==402
    assert client.get(url+"datasets/"+d["id"]+"/download",headers=h).is_success

def test_rule_evidence_uses_comparable_history():
    def results(limit, count):
        r = dict(kind="min", column="amount", limit=limit, active=True, severity="critical", name="Amount")
        return summarize({"amount":{"type":"numeric"}}, ["amount"], [("1",)]*count+[("9",)]*(20-count), 20, [r])
    old, new = results(5, 2), results(5, 6)
    change = compare(new, old, .2)[0]
    assert (change["before"], change["after"]) == (2, 6)
    assert compare(new,results(4,2),.2)[0]["before"]=="No comparable result"
    assert compare(new,None,.2)[0]["before"]=="No comparable result"


def test_cancel_at_term_boundary_and_meter(client, monkeypatch):
    from app.billing_admin import ManualProvider
    from app.core.config import settings
    monkeypatch.setattr(settings,"environment","development")
    h=register_and_login(client,"terms-check@example.com")
    url="/api/v1/subscription"
    def read():
        return client.get(url,headers=h).json()
    start=read()
    assert start["plan"]=="trial" and start["status"]=="active"
    with SessionLocal() as db:
        provider=ManualProvider(simulate=True)
        for name,term in [("business","monthly"),("starter","annual")]:
            provider.grant(db,start["id"],name,term)
            assert (read()["plan"],read()["period"],read()["status"])==(name,term,"active")
        assert client.post(url+"/cancel",headers=h).is_success
        assert read()["status"]=="canceling"
        db.get(Subscription,start["id"]).ends=utcnow()-timedelta(minutes=1)
        db.commit()
        assert read()["status"]=="expired"
        provider.grant(db,start["id"],"business","annual")
        sub=db.get(Subscription,start["id"])
        sub.ends=utcnow()-timedelta(days=settings.grace_days+1)
        db.commit()
        assert read()["status"]=="expired"
