"""Opt-in disposable MySQL 8.4 scenario. No external host or customer data."""
import os
import secrets
from types import SimpleNamespace
import pymysql
from cryptography.fernet import Fernet
from pydantic import SecretStr
from app.core.config import settings
from app.services.sources import catalog, snapshot
from app.services.postgres_source import credentials
from app.services.observations import compare


def run():
    if settings.environment != "development" or os.getenv("MYSQL_DATABASE") != "ddqa":
        raise RuntimeError("Use a fresh local ddqa MySQL fixture on port 16476.")
    settings.connector_key = SecretStr(Fernet.generate_key().decode())
    settings.mysql_sources = {"qa-mysql":{"workspace":"qa", "database":"ddqa", "user":"ddqa_reader",
        "address":"127.0.0.1", "port":16476, "exclude":["private_note"]}}
    pwd = secrets.token_hex(24)
    source = SimpleNamespace(workspace_id="qa", endpoint="qa-mysql", credential=credentials().encrypt(pwd.encode()).decode())
    monitor = SimpleNamespace(relation="orders", row_limit=50, rules=[])
    with pymysql.connect(host="127.0.0.1", port=16476, user="root", password=os.environ["MYSQL_ROOT_PASSWORD"],
                         database="ddqa", autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("CREATE TABLE orders(id int primary key, amount int, private_note text)")
        cur.executemany("INSERT INTO orders VALUES(%s, %s, 'hidden')", [(i,i%5) for i in range(100)])
        cur.execute("CREATE USER 'ddqa_reader'@'%%' IDENTIFIED BY %s", (pwd,))
        cur.execute("GRANT SELECT ON ddqa.orders TO 'ddqa_reader'@'%'")
        assert set(catalog(source)["orders"]["columns"]) == {"id","amount"}
        base = snapshot(source, monitor)
        assert (base["rows"],base["observed"]) == (100,50)
        cur.execute("UPDATE orders SET amount=NULL")
        assert any(c["metric"]=="Missing" for c in compare(snapshot(source,monitor),base,.2))
        cur.execute("GRANT INSERT ON ddqa.orders TO 'ddqa_reader'@'%'")
        try:
            catalog(source)
        except ValueError:
            print("MySQL discovery, bounded read, exclusion, missingness drift and writable-role rejection passed.")
        else:
            raise AssertionError("Accepted a writable user")


if __name__ == "__main__":
    run()
