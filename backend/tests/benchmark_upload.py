"""Run from backend with python -m tests.benchmark_upload. Uses only temporary files."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def peak_mib():
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        class Memory(ctypes.Structure):
            _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD),
                        ("peak", ctypes.c_size_t), ("other", ctypes.c_size_t * 7)]
        mem = Memory()
        mem.size = ctypes.sizeof(mem)
        ctypes.windll.kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Memory), wintypes.DWORD]
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        if not ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(mem), mem.size):
            raise ctypes.WinError()
        return mem.peak / 1048576
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1048576 if sys.platform == 'darwin' else 1024)


def measure(n, temp):
    os.environ.update(ENVIRONMENT="test", DATABASE_URL="sqlite:///" + (temp / "bench.db").as_posix(),
                      STORAGE_BACKEND="local", LOCAL_STORAGE_PATH=str(temp / "files"),
                      TEMP_DIR=str(temp / "tmp"), USE_CELERY="false", POSTGRES_SOURCES="{}")
    from fastapi.testclient import TestClient
    from app.main import app
    from app.services.loader import parse_tabular_bytes
    from app.services.profiling import profile_dataset
    path = temp / "sample.csv"
    with path.open("w", newline="", encoding="ascii") as out:
        out.write("row_id,amount,bucket\n")
        for i in range(n):
            out.write(f"{i},{i % 991 if i % 20 else ''},{i % 7}\n")
    raw = path.read_bytes()
    start = time.perf_counter()
    df = parse_tabular_bytes(raw, "sample.csv", "text/csv")[0]
    profile = profile_dataset(df)
    elapsed = time.perf_counter() - start
    assert len(df) == n and profile["missing_cells"] == n // 20
    del profile, df, raw
    with TestClient(app) as client:
        reg = client.post("/api/v1/auth/register", json={
            "email": "load@example.com", "full_name": "Benchmark", "password": "TestingOnly123!"})
        headers = {"Authorization": "Bearer " + reg.json()["access_token"]}
        with path.open("rb") as f:
            start = time.perf_counter()
            response = client.post("/api/v1/datasets/upload", headers=headers, files={"file": ("sample.csv", f, "text/csv")})
            api = time.perf_counter() - start
        print(json.dumps(dict(rows=n, bytes=path.stat().st_size, processing_s=round(elapsed, 3), api_s=round(api, 3),
                              peak_mib=round(peak_mib(), 1), status=response.status_code)), flush=True)
        assert response.is_success and response.json()["row_count"] == n


if __name__ == "__main__":
    if len(sys.argv) == 1:
        for n in (1000, 10000, 100000, 1000000):
            subprocess.run([sys.executable, "-m", "tests.benchmark_upload", str(n)], check=True)
    else:
        with tempfile.TemporaryDirectory(prefix="dd-benchmark-") as root:
            try:
                measure(int(sys.argv[1]), Path(root))
            finally:
                if "app.core.database" in sys.modules:
                    sys.modules["app.core.database"].engine.dispose()
