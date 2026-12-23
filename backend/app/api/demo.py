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


@router.get("/demo/orders/report")
def demonstration_report():
    from fastapi.responses import Response
    return Response(order_pdf(), media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="synthetic-order-investigation.pdf"'})


@lru_cache(maxsize=1)
def order_pdf():
    from io import BytesIO
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.colors import HexColor
    out = BytesIO()
    pdf = Canvas(out, pagesize=(612, 792))
    pdf.setTitle("DataDoctor AI | Synthetic order investigation")

    def line(x, y, text, size=11, bold=False, color="#161A17"):
        pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        pdf.setFillColor(HexColor(color))
        pdf.drawString(x, y, str(text))

    pdf.setFillColor(HexColor("#111412"))
    pdf.rect(0, 669, 612, 123, fill=1, stroke=0)
    line(42, 749, "DATADOCTOR AI    /    SYNTHETIC DEMONSTRATION", 11, True, "#B4F72B")
    line(42, 702, "Order import investigation", 25, True, "#FFFFFF")
    scans = orders()
    for i, row in enumerate(scans):
        line(42, 619-i*27, row["name"], 12, True)
        line(213, 619-i*27, row["incident"]["status"] if row["incident"] else "Baseline")
        line(337, 619-i*27, f'{row["rows"]} rows')
        line(433, 619-i*27, f'{row["quality"]}/100 quality')
    line(42, 504, "Validation failures", 15, True)
    for x, row in zip([210, 330, 450], scans):
        line(x, 466, row["name"], 11, True)
    for i, check in enumerate(scans[0]["checks"]):
        y = 435 - i * 28
        line(42, y, check["name"])
        for x, row in zip([210, 330, 450], scans):
            line(x, y, row["checks"][i]["failures"])
    line(42, 343, "Investigation and recovery", 15, True)
    for i, text in enumerate([
        f'The second import contains {scans[1]["duplicates"]} exact replays. Check upstream join and retry logs.',
        "Verify identifiers against the source by order key. Never invent a customer identity.",
        "Reload only after confirming which rows are replays. Recheck both validation rules.",
        "The corrected synthetic import matches the baseline order mapping.",
    ]):
        line(42, 309-i*22, text)
    line(42, 168, "How to read the score", 13, True)
    line(42, 143, "Scan quality = 100 x fraction of filled cells x fraction of nonduplicate records.", 10)
    line(42, 125, "Rules are evaluated separately. The score alone cannot establish business correctness.", 10)
    line(42, 60, "FICTIONAL DATA    /    NO CUSTOMER RECORDS    /    1 OF 1", 9, True)
    pdf.save()
    return out.getvalue()
