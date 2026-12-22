"""Next-scan forecasts. Choose on older data and evaluate on a disjoint tail."""
import numpy as np

LIMITS = {"rows":None,"quality":100,"missing_pct":100,"duplicate_pct":100,"findings":None}


def estimate(values, maximum):
    y = np.array(values,dtype=float)
    def predict(prefix, method):
        if method == "persistence":
            return prefix[-1]
        window = prefix[-12:]
        if method == "moving mean":
            return np.mean(window)
        slope, intercept = np.polyfit(np.arange(len(window)),window,1)
        value = max(0,intercept+slope*len(window))
        return min(value,maximum) if maximum else value

    def errors(method, start, end):
        return np.array([y[i] - predict(y[:i],method) for i in range(start,end)])
    # Never tune the method on the last ten evaluation observations.
    methods = ["persistence","moving mean","linear trend"]
    method = min(methods,key=lambda m:np.abs(errors(m,8,len(y)-10)).mean())
    residual = errors(method,len(y)-10,len(y))
    baseline = errors(methods[0],len(y)-10,len(y))
    point = float(predict(y,method))
    radius = float(np.quantile(np.abs(residual),.9,method="higher"))
    return {"method":method,"next":point,"lower":max(0,point-radius),
            "upper":min(maximum,point+radius) if maximum else point+radius,
            "mae":float(np.abs(residual).mean()),"rmse":float(np.sqrt(np.mean(residual**2))),
            "baseline_mae":float(np.abs(baseline).mean())}


def forecast(scans):
    if len(scans)<24:
        return {"reason":f"Need 24 consecutive scans. Only {len(scans)} in the current history window."}
    scans = scans[-60:]
    if any(s.status != "success" or not s.summary.get("observed") or s.summary.get("quality") is None for s in scans):
        return {"reason":"The latest history contains failed or empty observations."}
    if any((s.summary.get("window") or {}).get("kind") == "incremental" or
           s.summary.get("window") != scans[0].summary.get("window") or s.rules != scans[0].rules or
           s.summary["schema"] != scans[0].summary["schema"] for s in scans):
        return {"reason":"Use comparable, non-incremental scans with consistent fields and rules."}
    gaps=np.array([(b.created_at-a.created_at).total_seconds() for a,b in zip(scans,scans[1:])])
    if min(gaps)<=0 or max(abs(gaps-np.median(gaps)))>.25*np.median(gaps):
        return {"reason":"Scan spacing varies by more than 25% from its median."}
    series={k:[] for k in LIMITS}
    for scan in scans:
        s=scan.summary
        missing=[v["missing"] for v in s["fields"].values() if v["missing"] is not None]
        if not missing:
            return {"reason":"Missingness measurements unavailable."}
        series["rows"].append(s["rows"])
        series["quality"].append(s["quality"])
        series["missing_pct"].append(100*np.mean(missing))
        series["duplicate_pct"].append(100*s["duplicates"]/s["observed"])
        series["findings"].append(len(scan.changes))
    return {"scans":len(scans),"seconds":float(np.median(gaps)), "metrics":{
        k:estimate(v,LIMITS[k]) for k,v in series.items()}}
