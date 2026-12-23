import json
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import StreamRequestHandler, TCPServer
from threading import Thread
from pydantic import SecretStr
from app.core.database import SessionLocal
from app.core.config import settings
from app.models.accounts import AccountControl
from app.models.billing import Subscription
from app.models.entities import utcnow
from app.services.notifications import enqueue, summaries, deliver_one
from tests.conftest import register_and_login


def test_dispatch_and_history(client, monkeypatch):
    mail, hooks, requests = [], [], []

    class Mailbox(StreamRequestHandler):
        def handle(self):
            self.wfile.write(b"220 local test mailbox\r\n")
            while line := self.rfile.readline():
                if line.lower().startswith(b"quit"):
                    self.wfile.write(b"221 bye\r\n")
                    return
                if line.lower().startswith(b"data"):
                    self.wfile.write(b"354 send message\r\n")
                    mail.append(b"".join(iter(lambda: self.rfile.readline() or b".\r\n", b".\r\n")))
                self.wfile.write(b"250 OK\r\n")

    class Hook(BaseHTTPRequestHandler):
        def do_POST(self):
            # Consume the entire request before closing the local HTTP connection.
            requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            hooks.append(self.headers["Idempotency-Key"])
            self.send_response(503 if len(hooks) == 1 else 204)
            self.send_header("Content-Length", "0")
            self.end_headers()

    h = register_and_login(client, "alerts@example.com")
    other = register_and_login(client, "elsewhere@example.com")
    wid = client.get("/api/v1/workspaces", headers=h).json()["active"]
    url = "/api/v1/notifications"
    prefs = url + "/preferences"
    assert client.put(prefs, headers=h, json={"email": True}).status_code == 422
    assert client.put(prefs, headers=h, json={"quiet_from": 10}).status_code == 422
    now = utcnow() + timedelta(days=1)
    now = (now + timedelta(days=-now.weekday() + 7)).replace(hour=23)
    with SessionLocal() as db, TCPServer(("127.0.0.1", 0), Mailbox) as smtp, HTTPServer(("127.0.0.1", 0), Hook) as server:
        monkeypatch.setattr(settings, "smtp_host", "127.0.0.1")
        monkeypatch.setattr(settings, "smtp_sender", "test@example.com")
        monkeypatch.setattr(settings, "smtp_port", smtp.server_address[1])
        monkeypatch.setattr(settings, "notification_hooks", {wid: SecretStr(f"http://127.0.0.1:{server.server_port}/")})
        db.add(AccountControl(user_id=wid, verified_at=utcnow()))
        db.get(Subscription, wid).ends = now + timedelta(days=3)
        db.commit()
        for service in [smtp, server]:
            Thread(target=service.serve_forever, daemon=True).start()
        try:
            assert client.put(prefs, headers=h, json=dict(email=True, webhook=True, quiet_from=22, quiet_until=7,
                              minimum="critical")).is_success
            for severity in ["info", "critical", "critical"]:
                enqueue(db, wid, severity, severity, "Test alert")
            db.commit()
            for _ in range(2):
                assert deliver_one(db, now)
            assert not hooks and not mail
            for _ in range(2):
                assert deliver_one(db, now + timedelta(hours=9))
            items = client.get(url, headers=h).json()["items"]
            assert len(items) == 3 and any(i["status"] == "retry" and "503" in i["diagnostic"] for i in items)
            assert {i["channel"]: i["diagnostic"] for i in items if i["channel"] == "email"} == {"email": None}
            assert deliver_one(db, now + timedelta(hours=10))
            assert len(hooks) == 2 and hooks[0] == hooks[1] and len(mail) == 1
            assert requests[0] == requests[1]
            assert requests[0]["workspace"] == wid and requests[0]["id"] == hooks[0]
            assert requests[0]["message"] == "Test alert"
            assert b"Test alert" in mail[0]
            assert client.get(url, headers=other).json()["items"] == []
            assert client.put(prefs, headers=h, json={"daily": True, "weekly": True}).is_success
            summaries(db, now)
            summaries(db, now)
            assert client.get(url, headers=h).json()["unread"] == 4
            assert client.post(url + "/read", headers=h).is_success
            assert client.get(url, headers=h).json()["unread"] == 0
        finally:
            smtp.shutdown()
            server.shutdown()
