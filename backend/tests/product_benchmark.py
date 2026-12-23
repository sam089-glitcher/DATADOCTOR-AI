"""Run with python -m tests.product_benchmark. A fresh temporary application for each input."""
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tests.benchmark_upload import peak_mib

CASES = {"wide": (1000, 100), "text": (10000, 4), "mixed": (100000, 5),
         "sparse": (500000, 3), "numeric": (1000000, 2)}


def generate(case):
    n, w = CASES[case]
    stream = io.StringIO()
    stream.write(",".join(f"field_{j}" for j in range(w)) + "\n")
    for i in range(n):
        if case == "wide":
            row = [(i * (k+1) + k) % 733 for k in range(w)]
        elif case == "text":
            row = [i, f"Delivery {i} requested at reception. " * 6, i % 16, i % 5]
        elif case == "mixed":
            row = [f"SKU{i:08d}", i % 200, "north" if i % 2 else "west", i % 5 == 0, i / 100]
        elif case == "sparse":
            row = [i, "" if i % 2 else i % 250, "" if i % 4 else i % 130]
        else:
            row = [i, i % 347]
        stream.write(",".join(map(str, row)) + "\n")
    return stream.getvalue().encode()


def run(case, root):
    os.environ.update(ENVIRONMENT="test", DATABASE_URL="sqlite:///"+(root/"test.db").as_posix(),
                      LOCAL_STORAGE_PATH=str(root/"private"), TEMP_DIR=str(root/"tmp"),
                      STORAGE_BACKEND="local", USE_CELERY="false", SMTP_HOST="", NOTIFICATION_HOOKS="{}",
                      MONGO_SOURCES="{}", MYSQL_SOURCES="{}", POSTGRES_SOURCES="{}", FILE_SOURCES="{}",
                      PLAN_OVERRIDES="{}", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    from app.core.database import engine
    from app.main import app
    from app.services.loader import parse_tabular_bytes
    from app.services.profiling import profile_dataset
    from fastapi.testclient import TestClient

    raw = generate(case)
    data = {"case":case, "shape":CASES[case], "bytes":len(raw)}
    samples = []
    stop = threading.Event()
    def sample():
        prev, cpu = time.perf_counter(), time.process_time()
        while not stop.wait(.25):
            t, c = time.perf_counter(), time.process_time()
            samples.append((c-cpu)/(t-prev))
            prev, cpu = t, c
    clock = threading.Thread(target=sample, daemon=True)
    clock.start()
    try:
        t = time.perf_counter()
        df = parse_tabular_bytes(raw, "orders.csv", "text/csv")[0]
        data["parse_s"] = round(time.perf_counter()-t, 3)
        t = time.perf_counter()
        profile = profile_dataset(df)
        data["profile_s"] = round(time.perf_counter()-t, 3)
        assert df.shape == CASES[case] and profile["missing_cells"] == (625000 if case == "sparse" else 0)
        del df, profile
        with TestClient(app) as client:
            def call(method, path, **kwargs):
                res=client.request(method, "/api/v1/"+path, **kwargs)
                res.raise_for_status()
                return res.json()
            def account(i):
                auth = call("POST","auth/register",json=dict(email=f"test{i}@example.com",
                            password="TestOnly-3381!",full_name="Synthetic Tester"))
                return {"Authorization":"Bearer "+auth["access_token"]}
            h=account(0)
            t=time.perf_counter()
            ds=call("POST","datasets/upload",headers=h,files={"file":("orders.csv",raw,"text/csv")})
            data["upload_s"]=round(time.perf_counter()-t,3)
            assert ds["row_count"]==CASES[case][0]
            path="datasets/"+ds["id"]
            t=time.perf_counter()
            key=call("POST",path+"/profile",headers=h,json={"run_async":True})["job_id"]
            while time.perf_counter()-t < 300:
                job=call("GET","jobs/"+key,headers=h)
                if job["status"] in {"completed","failed"}:
                    break
                time.sleep(.25)
            assert job["status"]=="completed",job["status"]
            from datetime import datetime
            created, started, finished = (datetime.fromisoformat(job[k]) for k in ("created_at", "started_at", "completed_at"))
            data["queue_s"]=round((started-created).total_seconds(),4)
            data["analysis_s"]=round((finished-started).total_seconds(),4)
            data["job_s"]=round(time.perf_counter()-t,3)
            t=time.perf_counter()
            call("POST",path+"/reports",headers=h,json={"report_type":"quality","report_format":"pdf"})
            data["pdf_s"]=round(time.perf_counter()-t,3)
            def dashboard(headers):
                t=time.perf_counter()
                for endpoint in ["datasets","jobs","monitoring/summary"]:
                    call("GET",endpoint,headers=headers)
                return round(1000*(time.perf_counter()-t),2)
            data["dashboard_ms"]=dashboard(h)
            if case=="wide":
                others=[account(i) for i in range(1,4)]
                with ThreadPoolExecutor(4) as pool:
                    data["concurrent_ms"]=list(pool.map(dashboard,[h,*others]))
            data["sql_bytes"]=sum(f.stat().st_size for f in root.glob("test.db*"))
            data["private_bytes"]=sum(f.stat().st_size for f in (root/"private").rglob("*") if f.is_file())
    finally:
        stop.set()
        clock.join()
        engine.dispose()
    data["peak_mib"]=round(peak_mib(),1)
    data["peak_cores"]=round(max(samples,default=0),2)
    print(json.dumps(data),flush=True)


if __name__ == "__main__":
    if len(sys.argv)==1:
        for case in CASES:
            subprocess.run([sys.executable,"-m","tests.product_benchmark",case],check=True)
    else:
        with tempfile.TemporaryDirectory(prefix="dd-product-") as tmp:
            run(sys.argv[1],Path(tmp))
