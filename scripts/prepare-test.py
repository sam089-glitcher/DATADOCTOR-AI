"""Create a new loopback-only fixture. Generated settings are never overwritten."""
from pathlib import Path
from secrets import token_hex, token_urlsafe
import sys

if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.argv[1].isalnum():
        raise SystemExit("Pass a fresh alphanumeric fixture name.")
    root = Path(__file__).resolve().parents[1] / "backend" / ".pytest_cache" / sys.argv[1]
    root.mkdir(exist_ok=False, parents=True)
    (root / "orders.csv").write_text("order_id,amount\n" + "".join(f"{i},{i+10}\n" for i in range(1,101)))
    (root / "test.env").write_text(
        f"SECRET_KEY={token_hex(32)}\nPOSTGRES_PASSWORD={token_hex(24)}\n"
        f"MINIO_ROOT_PASSWORD={token_hex(24)}\nCONNECTOR_KEY={token_urlsafe(32)}=\n"
        "CORS_ORIGINS='[\"http://localhost:13274\"]'\n"
        "FILE_SOURCES='{\"orders-demo\":{\"path\":\"/tmp/orders.csv\",\"workspace\":\"local-demo\"}}'\n"
        "NEXT_PUBLIC_SITE_URL=http://localhost:13274\nNEXT_PUBLIC_API_URL=http://localhost:8001\n")
    (root / "compose.yml").write_text(f"""services:
  api:
    ports: !override ["127.0.0.1:8001:8000"]
    environment:
      RATE_LIMIT_PER_MINUTE: "2000"
    volumes: &fixture ["{(root / 'orders.csv').as_posix()}:/tmp/orders.csv:ro"]
  web:
    ports: !override ["127.0.0.1:13274:3000"]
  monitor:
    volumes: *fixture
""")
    print("Test fixture ready in", root)
