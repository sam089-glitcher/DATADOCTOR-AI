"""Public, fixed-input demo. No database session or user data is used."""
from functools import lru_cache
from fastapi import APIRouter
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.model_selection import cross_val_score, KFold
from sklearn.pipeline import make_pipeline
from app.services.observations import compare, summarize
from app.services.prescriptions import prescribe
from app.services.profiling import profile_dataset

router = APIRouter(tags=["demo"])


@router.get("/demo")
@lru_cache(maxsize=1)
def demonstration():
    rng = np.random.default_rng(42)
    distance = rng.uniform(1,100,180).round(2)
    base = pd.DataFrame({"distance_km":distance, "items":rng.integers(1,15,len(distance))})
    base["minutes"] = (5+distance*.8+base["items"]*1.25+rng.normal(0,4,len(distance))).round(2)
    damaged = base.copy()
    damaged.loc[::4,"distance_km"] = np.nan
    damaged["items"] += 12
    repaired = base.copy()
    schema = {c:{"type":"numeric","nullable":True} for c in base}
    rules = [dict(name="Distance present",kind="not_null",column="distance_km",active=True,severity="critical")]
    result, first = [], None
    for name, df in [("Baseline",base), ("Import fault",damaged), ("Corrected import",repaired)]:
        rows = [tuple(None if pd.isna(v) else str(v) for v in row) for row in df.itertuples(index=False,name=None)]
        s = summarize(schema,list(df),rows,len(df),rules)
        profile = profile_dataset(df)
        errors = -cross_val_score(make_pipeline(SimpleImputer(strategy="median"),Ridge()),
            df[["distance_km","items"]],df["minutes"],scoring="neg_mean_absolute_error",
            cv=KFold(n_splits=5,shuffle=True,random_state=42))
        result.append({"name":name,"rows":len(df),"missing":profile["missing_cells"],"health":profile["quality_score"],
                       "quality":s["quality"],"checks":s["results"],"changes":compare(s,first,.2),
                       "advice":prescribe(df,profile,"minutes"),"mae":round(float(errors.mean()),2)})
        if first is None:
            first=s
    return result


@router.get("/demo/orders")
@lru_cache(maxsize=1)
def orders():
    """In-memory incident replay. No workspace, credentials, persisted jobs or notifications."""
    raw = pd.DataFrame({"order_id": [f"O{i:04}" for i in range(240)],
                        "customer_id": [f"C{i%73:03}" for i in range(240)],
                        "amount": [round(12 + i * 7.49 % 113, 2) for i in range(240)]})
    broken = raw.copy()
    broken.loc[::5, "customer_id"] = None
    broken = pd.concat([broken, broken.iloc[1:41:5]], ignore_index=True)
    # Simulate a verified source re-export, reconciling by the known unique order key.
    fixed = broken.drop_duplicates().copy()
    fixed["customer_id"] = fixed["order_id"].map(raw.set_index("order_id")["customer_id"])
    assert fixed.reset_index(drop=True).equals(raw)
    schema = {c:{"type":"numeric" if c == "amount" else "text", "nullable":True} for c in raw}
    rules = [dict(name="Customer ID required", kind="not_null", column="customer_id", active=True, severity="critical"),
             dict(name="Unique order ID", kind="unique", column="order_id", active=True, severity="critical")]
    snapshots = []
    reference = incident = None
    for label, rows in [("Healthy import",raw), ("Import fault",broken), ("Verified reload",fixed)]:
        values = [tuple(None if pd.isna(x) else str(x) for x in row)
                  for row in rows.itertuples(index=False, name=None)]
        scan = summarize(schema, list(schema), values, len(rows), rules)
        changes = compare(scan, reference, .1)
        if changes:
            incident = {"status":"Open", "first_scan":len(snapshots)+1, "findings":changes}
        elif incident:
            incident = {**incident, "status":"Resolved"}
        profile = profile_dataset(rows)
        snapshots.append(dict(name=label, rows=len(rows), missing=scan["fields"]["customer_id"]["missing"],
                              duplicates=scan["duplicates"], quality=scan["quality"], checks=scan["results"],
                              incident=incident, changes=changes, advice=prescribe(rows, profile, None)))
        if reference is None:
            reference = scan
    return snapshots
