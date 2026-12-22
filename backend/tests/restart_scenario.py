"""Queue synthetic work while two consumers are stopped, then wait for an operator restart."""
import argparse
import time
from uuid import uuid4

import httpx


def scenario(port: int):
    with httpx.Client(base_url=f"http://127.0.0.1:{port}/api/v1/", timeout=30, trust_env=False) as client:
        def request(method, path, **kwargs):
            response = client.request(method, path, **kwargs)
            response.raise_for_status()
            return response.json()

        auth = request("POST", "auth/register", json={"email": f"{uuid4()}@example.com",
                       "password": uuid4().hex, "full_name": "Restart QA"})
        client.headers["Authorization"] = "Bearer " + auth["access_token"]
        registry = request("GET", "monitoring")
        assert registry["engines"].get("orders-demo") == "File", "Requires the dedicated loopback fixture"
        src = request("POST", "monitoring/sources", json={"name": "Restart test", "endpoint": "orders-demo"})
        monitor = request("POST", "monitoring/monitors", json={"source_id": src["id"],
                          "relation": "import", "interval": 60})
        dataset = request("POST", "datasets/upload", files={"file": ("input.csv", b"a,b\n1,3\n2,4\n3,7\n")})
        jobs = [request("POST", f"datasets/{dataset['id']}/profile", json={"run_async": True})["job_id"]
                for _ in range(2)]

        def progress():
            statuses = [request("GET", f"jobs/{job}")["status"] for job in jobs]
            scans = next(item["scans"] for item in request("GET", "monitoring")["monitors"]
                         if item["id"] == monitor["id"])
            return statuses, [scan["status"] for scan in scans]

        assert progress() == (["pending", "pending"], []), "Stop the test worker and monitor first"
        print("Two jobs pending and scan due. Start the isolated worker and monitor.", flush=True)
        end = time.monotonic() + 240
        while time.monotonic() < end:
            time.sleep(4)
            statuses, scans = progress()
            if statuses == ["completed", "completed"] and scans == ["success"]:
                request("POST", f"monitoring/monitors/{monitor['id']}/pause")
                print("Both jobs completed and one scheduled scan succeeded.")
                return
        raise AssertionError((statuses, scans))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--disposable-loopback-port", type=int, required=True)
    scenario(parser.parse_args().disposable_loopback_port)
