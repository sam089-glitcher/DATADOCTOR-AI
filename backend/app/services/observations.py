"""Bounded measurements. Retain aggregate evidence, never sampled rows."""
from datetime import datetime, timezone, timedelta
from collections import Counter
import hmac
import math
import numpy as np
from scipy.spatial.distance import jensenshannon
from scipy.stats import wasserstein_distance
from app.core.config import settings

NUMERIC = {"int2", "int4", "int8", "numeric", "float4", "float8"}


def number(value):
    try:
        n = float(value)
        if math.isfinite(n):
            return n
    except (ValueError, TypeError):
        pass
    return None


def instant(value):
    try:
        stamp = datetime.fromisoformat(value)
        return stamp.astimezone(timezone.utc) if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError, OverflowError):
        return None


def check(rule, data, count):
    kind, col, limit = rule["kind"], rule["column"], rule.get("limit")
    if kind in {"row_min", "row_max"}:
        return int(count < limit if kind == "row_min" else count > limit)
    if col not in data:
        return None
    values = data[col]
    valid = [v for v in values if v is not None]
    if kind in {"less_equal", "date_before", "required_if", "unique_pair", "member_of"}:
        other = data.get(rule["other"])
        if other is None:
            return None
        if kind == "member_of":
            reference = set(other)
            return sum(v not in reference for v in valid)
        if kind == "required_if":
            return sum(a is None and b in rule["allowed"] for a, b in zip(values, other))
        pairs = [(a, b) for a,b in zip(values, other) if a is not None and b is not None]
        if kind == "unique_pair":
            return len(pairs) - len(set(pairs))
        parse = instant if kind == "date_before" else number
        return sum(a is None or b is None or a > b for a,b in ((parse(x),parse(y)) for x,y in pairs))
    if kind == "fresh_hours":
        times = [instant(v) for v in valid]
        if not times or any(t is None for t in times):
            return None
        now = datetime.now(timezone.utc)
        return int(not now - timedelta(hours=limit) <= max(times) <= now)
    if kind in {"mean_min", "mean_max"}:
        nums = [number(v) for v in valid]
        if not nums or None in nums:
            return None
        mean = math.fsum(n / len(nums) for n in nums)
        return int(mean < limit if kind == "mean_min" else mean > limit)
    if kind == "not_null":
        return len(values) - len(valid)
    if kind == "unique":
        return len(valid) - len(set(valid))
    if kind == "missing_pct":
        return int(bool(values) and 100 * (len(values) - len(valid)) / len(values) > limit)
    if kind == "allowed":
        return sum(v not in rule["allowed"] for v in valid)
    if kind in {"min", "max"}:
        return sum(n is None or (n < limit if kind == "min" else n > limit) for n in map(number, valid))
    raise ValueError("Unknown rule type.")


def summarize(schema, selected, rows, count, rules):
    size = len(rows)
    data = {name: [r[i] for r in rows] for i, name in enumerate(selected)}
    missing = sum(v is None for row in rows for v in row)
    duplicates = size - len(set(rows))
    stats = {}
    for col, values in data.items():
        valid = [v for v in values if v is not None]
        item = {"n": len(valid), "cardinality": len(set(valid)),
                "missing": 1 - len(valid) / size if size else None}
        if schema[col]["type"] in NUMERIC:
            nums = [n for n in map(number, valid) if n is not None]
            item["invalid"] = len(valid) - len(nums)
            if len(nums) >= 30:
                item["quantiles"] = np.quantile(nums, np.linspace(0, 1, 101)).tolist()
        elif len(valid) >= 30 and item["cardinality"] <= 50:
            # Do not persist category labels. Stable keyed digests allow alignment between scans.
            item["frequencies"] = {hmac.digest(settings.secret_key.encode(), v.encode(), "sha256").hex(): n
                                   for v, n in Counter(valid).items()}
        stats[col] = item
    quality = None
    if size:
        quality = round(100 * (1 - missing / (size * len(selected))) * (1 - duplicates / size), 2)
    return {"rows": count, "observed": size, "sampled": size < count,
            "schema": schema, "fields": stats, "duplicates": duplicates, "quality": quality,
            "results": [{**r, "failures": check(r, data, count)} for r in rules if r["active"]]}


def compare(current, baseline, threshold):
    findings = []
    def add(metric, column, before, after, possible, next_step, severity="warning"):
        findings.append(dict(metric=metric, column=column, before=before, after=after,
                             possible=possible, next_step=next_step, severity=severity))

    for result in current["results"]:
        if result["failures"] != 0:
            prior = next((old["failures"] for old in (baseline or {}).get("results", [])
                          if {k:v for k,v in old.items() if k != "failures"} ==
                             {k:v for k,v in result.items() if k != "failures"}), None)
            add(result["name"], result["column"], prior if prior is not None else "No comparable result",
                result["failures"] if result["failures"] is not None else "Unavailable or invalid input",
                "The incoming data may no longer follow the contract.",
                "Check the source mapping and validation limits.", result["severity"])
    if not baseline:
        return findings
    previous, latest = baseline["schema"], current["schema"]
    for col in sorted(previous.keys() | latest.keys()):
        if previous.get(col) != latest.get(col):
            add("Schema change", col, previous.get(col), latest.get(col),
                "A migration or renamed field may have changed the schema.",
                "Review upstream migrations and dependent queries.", "critical")
    old, new = baseline["rows"], current["rows"]
    if old != new and abs(new - old) / max(1, old) >= threshold:
        add("Row count", None, old, new, "The import size or schedule may have changed.", "Check load completion and filters.")
    if baseline["observed"] and current["observed"]:
        a, b = [x["duplicates"] / x["observed"] for x in (baseline, current)]
        if abs(a-b) >= threshold:
            add("Duplicate fraction", None, a, b, "A batch may have been replayed.", "Verify the source key and batch identifiers.")
    for col, now in current["fields"].items():
        if col not in baseline["fields"] or previous.get(col) != latest[col]:
            continue
        ref = baseline["fields"][col]
        for key in ["missing", "cardinality"]:
            a, b = ref[key], now[key]
            if a is None or b is None:
                continue
            delta = abs(a-b) if key == "missing" else abs(a-b) / max(1, a)
            if delta >= threshold or math.isclose(delta, threshold, rel_tol=1e-12):
                add(key.title(), col, a, b, "Source coverage or sample composition may have shifted.",
                    "Compare null handling and distinct values in the two batches.")
        if "quantiles" in ref and "quantiles" in now:
            q = ref["quantiles"]
            scale = q[75] - q[25] or max(abs(q[50]), 1)
            effect = wasserstein_distance(q, now["quantiles"]) / scale
            method = "Approx. Wasserstein / reference scale"
        elif "frequencies" in ref and "frequencies" in now:
            p, q = ref["frequencies"], now["frequencies"]
            keys = sorted(p.keys() | q.keys())
            effect = jensenshannon([p.get(k, 0) for k in keys], [q.get(k, 0) for k in keys], base=2)
            method = "Jensen–Shannon distance"
        else:
            continue
        if effect >= threshold:
            add(method, col, 0, round(float(effect), 5), "Population mix, units or sampling may have changed.",
                "Check source filters and compare representative batches. This measures data drift only.")
    return findings
