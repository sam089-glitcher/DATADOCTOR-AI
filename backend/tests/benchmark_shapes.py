"""Synthetic CSV benchmarks. Each case runs in a fresh process with isolated SQLite storage."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from tests.benchmark_upload import peak_mib


def measure(case, root):
    os.environ.update(ENVIRONMENT="test", DATABASE_URL="sqlite:///" + (root/"bench.db").as_posix(),
                      STORAGE_BACKEND="local",LOCAL_STORAGE_PATH=str(root/"files"),TEMP_DIR=str(root/"tmp"),
                      SMTP_HOST="",USE_CELERY="false",POSTGRES_SOURCES="{}",MYSQL_SOURCES="{}",MONGO_SOURCES="{}",
                      FILE_SOURCES="{}",NOTIFICATION_HOOKS="{}",PLAN_OVERRIDES="{}")
    import numpy as np
    import pandas as pd
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.database import engine
    from app.services.loader import parse_tabular_bytes
    from app.services.profiling import profile_dataset

    rng=np.random.default_rng(42)
    if case=="wide":
        values=rng.normal(size=(2000,150)).round(4)
        values[rng.random(values.shape)<.08]=np.nan
        frame=pd.DataFrame(values,columns=[f"measure_{i}" for i in range(150)])
    elif case=="text":
        frame=pd.DataFrame({"id":range(12000), "description":[f"Parcel {i}, line item and dispatch note. "*8
            for i in range(12000)],"zone":rng.choice(["north","east","west"],12000)})
        frame.loc[::10,"description"]=None
    else:
        n=30000
        frame=pd.DataFrame({"id":range(n),"amount":rng.lognormal(size=n).round(2),
            "time":pd.date_range("2025-01-01",periods=n,freq="min"),"region":rng.choice(["east","west","south"],n),
            "approved":rng.choice([True,False],n),"units":rng.integers(1,500,n)})
        frame.loc[:4999,["amount","region"]]=None
    shape=frame.shape
    missing=int(frame.isna().sum().sum())
    raw=frame.to_csv(index=False).encode()
    del frame
    t=time.perf_counter()
    data=parse_tabular_bytes(raw,"shape.csv","text/csv")[0]
    stats=profile_dataset(data)
    cpu=time.perf_counter()-t
    assert (stats["rows"],stats["columns_count"])==shape and stats["missing_cells"]==missing
    del data,stats
    try:
        with TestClient(app) as client:
            reg=client.post("/api/v1/auth/register",json={"email":"shape@example.com","full_name":"QA Shape","password":"TestOnly123!"})
            h={"Authorization":"Bearer "+reg.json()["access_token"]}
            t=time.perf_counter()
            r=client.post("/api/v1/datasets/upload",files={"file":("shape.csv",raw,"text/csv")},headers=h)
            elapsed=time.perf_counter()-t
            print(json.dumps(dict(case=case,shape=shape,bytes=len(raw),missing=missing,parse_profile_s=round(cpu,3),
                api_s=round(elapsed,3),peak_mib=round(peak_mib(),1),status=r.status_code)),flush=True)
            assert r.is_success and r.json()["row_count"]==shape[0]
    finally:
        engine.dispose()


if __name__=="__main__":
    if len(sys.argv)==1:
        for case in ["wide","text","mixed"]:
            subprocess.run([sys.executable,"-m","tests.benchmark_shapes",case],check=True)
    else:
        with tempfile.TemporaryDirectory(prefix="dd-shapes-") as path:
            measure(sys.argv[1],Path(path))
