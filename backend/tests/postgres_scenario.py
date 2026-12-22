"""Opt-in local integration test. Only run in a disposable ddqa_source cluster.

The fixture writer creates a fresh schema for this test. The application uses
a different role and an isolated temporary SQLite application store.
"""
import json
import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from uuid import uuid4

from cryptography.fernet import Fernet
import psycopg
from psycopg import sql


def scenario(root):
    if os.getenv("PGHOST") != "127.0.0.1" or os.getenv("PGUSER") != "ddtest" or os.getenv("PGDATABASE") != "ddqa_source":
        raise RuntimeError("Requires a separate local QA cluster and dedicated ddtest fixture writer.")
    port = int(os.environ["PGPORT"])
    password = os.environ["DD_DEMO_PASSWORD"]
    schema = "ddqa_" + uuid4().hex
    endpoint = {"workspace": "local-demo", "host": "localhost", "address": "127.0.0.1",
                "port": port, "database": "ddqa_source", "schema": schema, "user": "ddqa_reader"}
    os.environ.update(DATABASE_URL="sqlite:///" + (root / "qa.db").as_posix(), ENVIRONMENT="development",
                      STORAGE_BACKEND="local", LOCAL_STORAGE_PATH=str(root / "files"), TEMP_DIR=str(root / "tmp"),
                      CONNECTOR_KEY=Fernet.generate_key().decode(), SECRET_KEY=secrets.token_urlsafe(32),
                      POSTGRES_SOURCES=json.dumps({"orders-demo":endpoint}), PLAN_OVERRIDES="{}", USE_CELERY="false")
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.database import engine, SessionLocal
    from app.models.monitoring import Source
    from app.monitor_worker import run_once
    from app.services.postgres_source import reader

    table = sql.Identifier(schema, "orders")
    try:
        with psycopg.connect(host="127.0.0.1", hostaddr="127.0.0.1", port=port, user="ddtest",
                             dbname="ddqa_source", autocommit=True) as writer, TestClient(app) as client:
            writer.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
            writer.execute(sql.SQL("GRANT USAGE ON SCHEMA {} TO ddqa_reader").format(sql.Identifier(schema)))
            writer.execute(sql.SQL("CREATE TABLE {} AS SELECT i AS id, 10+i%5 AS amount FROM generate_series(1,100) i").format(table))
            writer.execute(sql.SQL("GRANT SELECT ON {} TO ddqa_reader").format(table))

            token = client.post("/api/v1/auth/register", json={"email":"demo@example.com", "full_name":"QA owner",
                                "password":secrets.token_urlsafe(24)}).json()["access_token"]
            headers = {"Authorization":"Bearer " + token}
            base = "/api/v1/monitoring"

            def post(path, data=None):
                r = client.post(base + path, json=data, headers=headers)
                r.raise_for_status()
                return r.json()

            source = post("/sources", {"name":"Test", "endpoint":"orders-demo", "password":password})
            assert "orders" in source["tables"]
            with SessionLocal() as db:
                stored = db.get(Source, source["id"])
                assert password not in stored.credential
                with reader(stored) as (conn, _):
                    assert conn.execute("SHOW transaction_read_only").fetchone()[0] == "on"
                    assert not conn.execute("SELECT has_table_privilege(current_user, %s, 'UPDATE')",
                                            (schema + ".orders",)).fetchone()[0]
            monitor = post("/monitors", {"source_id":source["id"], "relation":"orders", "interval":60,
                           "rules":[{"kind":"min","name":"Positive","column":"amount","limit":0}]})["id"]

            def step(first=False):
                if not first:
                    post("/monitors/" + monitor + "/scan")
                assert run_once(monitor)
                response = client.get(base, headers=headers)
                assert password not in response.text
                item = response.json()["monitors"][0]
                assert item["scans"][0]["status"] == "success"
                return item

            assert step(True)["scans"][0]["rows"] == 100
            writer.execute(sql.SQL("UPDATE {} SET amount=-5").format(table))
            incident = step()["incidents"][0]
            assert any("Wasserstein" in f["metric"] for f in incident["findings"])
            post("/incidents/" + incident["id"] + "/acknowledge")
            assert step()["incidents"][0]["occurrences"] == 2
            writer.execute(sql.SQL("UPDATE {} SET amount=10+id%5").format(table))
            assert step()["incidents"][0]["resolved"]
            writer.execute(sql.SQL("ALTER TABLE {} ADD COLUMN batch_id int").format(table))
            findings = step()["incidents"][0]["findings"]
            assert any(f["metric"] == "Schema change" for f in findings)
            from app.core.config import settings
            from app.services.postgres_source import snapshot
            from app.models.monitoring import Monitor
            writer.execute(sql.SQL("ALTER TABLE {} ADD PRIMARY KEY (id), ADD COLUMN loaded timestamptz DEFAULT now()").format(table))
            cfg = settings.postgres_sources["orders-demo"]
            cfg["exclude"] = ["batch_id"]
            cfg["windows"] = {"orders":{"kind":"incremental","column":"id"}}
            with SessionLocal() as db:
                current = db.get(Monitor, monitor)
                current.row_limit = 40
                src = db.get(Source, current.source_id)
                for remaining in (100,60,20,0):
                    result = snapshot(src, current)
                    assert result["rows"] == remaining and "batch_id" not in result["schema"]
                    current.previous_window = result["window"]
                cfg["windows"]["orders"] = {"kind":"rolling_hours","column":"loaded","hours":3}
                assert snapshot(src, current)["rows"] == 100
            print("Passed windows, source access, drift, acknowledgment, deduplication, recovery and schema comparison.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    with TemporaryDirectory(prefix="dd-scenario-") as temp:
        scenario(Path(temp))
