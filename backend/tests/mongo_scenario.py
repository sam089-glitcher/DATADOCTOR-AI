"""Against an empty loopback mongod --auth on 16477, in an isolated temporary data directory."""
import secrets
from types import SimpleNamespace
from pymongo import MongoClient
from cryptography.fernet import Fernet
from pydantic import SecretStr
from app.core.config import settings
from app.services.postgres_source import credentials
from app.services.mongo_source import read


def scenario():
    if settings.environment != "development":
        raise RuntimeError("Development only.")
    url = "mongodb://127.0.0.1:16477"
    admin, reader = secrets.token_hex(24), secrets.token_hex(24)
    with MongoClient(url, serverSelectionTimeoutMS=4000) as client:
        client.admin.command("createUser", "fixture", pwd=admin, roles=["root"])
    with MongoClient(url, username="fixture", password=admin, authSource="admin") as writer:
        writer.ddqa.command("createUser", "reader", pwd=reader, roles=["read"])
        writer.ddqa.orders.insert_many([{"id":i, "name":"private", "amount":None if i%2 else 9} for i in range(100)])
        settings.connector_key = SecretStr(Fernet.generate_key().decode())
        settings.mongo_sources = {"qa":{"workspace":"local-demo","address":"127.0.0.1","port":16477,"user":"reader",
            "database":"ddqa", "collections":{"orders":["id","amount"]}}}
        source = SimpleNamespace(endpoint="qa", credential=credentials().encrypt(reader.encode()).decode())
        m = SimpleNamespace(relation="orders", row_limit=50, rules=[])
        assert list(read(source)["orders"]["columns"]) == ["id","amount"]
        summary = read(source, m)
        assert summary["rows"] == 100 and summary["observed"] == 50 and "private" not in str(summary)
        assert summary["fields"]["amount"]["missing"] == .5
        writer.ddqa.command("updateUser","reader",roles=["readWrite"])
        try:
            read(source, m)
        except ValueError:
            print("MongoDB discovery, field allowlist, sampling, missing values and writable-role rejection passed.")
        else:
            raise AssertionError("Accepted readWrite role.")


if __name__ == "__main__":
    scenario()
