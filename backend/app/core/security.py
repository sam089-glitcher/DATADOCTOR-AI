import base64
import hashlib
import re
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from threading import Lock
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import bcrypt
import jwt
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models.entities import Dataset, User, new_id, utcnow
from app.models.tenancy import DatasetScope, LoginSession, Membership, Workspace


bearer_scheme = HTTPBearer(auto_error=False)


def _digest_password(password: str) -> bytes:
    digest = hashlib.sha256(password.encode("utf-8")).digest()
    return base64.b64encode(digest)


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(_digest_password(password), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(_digest_password(plain_password), hashed_password.encode("utf-8"))
    except Exception:
        return False


def create_access_token(db: Session, subject: str, expires_delta: timedelta | None = None) -> str:
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    sid = new_id()
    db.add(LoginSession(id=sid, user_id=subject, expires_at=expire))
    payload = {
        "jti": sid,
        "sub": subject,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> tuple[str, str]:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        subject = payload.get("sub")
        if not subject or not payload.get("jti") or not payload.get("exp"):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.")
        return str(subject), payload["jti"]
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.") from exc


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials if credentials else request.cookies.get("dd_session")
    if not token:
        raise HTTPException(401, "Authentication required.")
    if not credentials and request.method not in {"GET", "HEAD"}:
        if request.headers.get("X-DD-Browser") != "1" or request.headers.get("origin") not in settings.cors_origins:
            raise HTTPException(403, "Untrusted browser request.")
    uid, sid = decode_access_token(token)
    session = db.query(LoginSession).filter(LoginSession.id == sid, LoginSession.user_id == uid,
                                             LoginSession.expires_at > utcnow()).first()
    user = db.get(User, uid)
    if not session or not user or not user.is_active:
        raise HTTPException(401, "Session expired. Sign in again.")
    user.session_id = sid
    wid = request.headers.get("X-Workspace-Id") or uid
    if request.url.path.endswith("/auth/logout"):
        wid = uid
    membership = db.get(Membership, (uid, wid))
    if not membership:
        raise HTTPException(403, "Workspace access denied.")
    user.workspace_id = wid
    user.organization_id = db.get(Workspace, wid).organization_id
    user.role = membership.role
    from app.services.plans import require
    path = request.url.path
    if user.role != "owner":
        require(db, user.organization_id, "teams")
    if path.startswith("/api/v1/datasets") and request.method in {"POST", "PATCH"}:
        feature = "training_jobs" if path.endswith(("/train-baseline", "/models/train")) else None
        require(db, user.organization_id, feature)
    if path.startswith("/api/v1/datasets") and request.method not in {"GET", "HEAD"}:
        if user.role == "viewer" or (user.role == "analyst" and (
                request.method in {"PATCH", "DELETE"} or path.endswith(("/upload", "/apply", "/rollback")))):
            raise HTTPException(403, "Your workspace role cannot perform this action.")
    return user


def workspace_datasets(db, user):
    return db.query(Dataset).join(DatasetScope).filter(DatasetScope.workspace_id == user.workspace_id)


def get_owned_dataset(dataset_id: str, current_user: User, db: Session) -> Dataset:
    dataset = workspace_datasets(db, current_user).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(404, "Dataset not found.")
    return dataset


def sanitize_filename(filename: str) -> str:
    base = re.sub(r"[^a-zA-Z0-9._-]+", "_", (filename or "dataset").replace("\\", "/").split("/")[-1])
    base = base.strip("._")
    return base[:120] or "dataset"


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window rate limiter per client IP and route category."""

    def __init__(self, max_requests_per_minute: int):
        self.max_requests = max_requests_per_minute
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, limit_override: int | None = None) -> None:
        limit = limit_override or self.max_requests
        if limit <= 0:
            return
        now = time.monotonic()
        cutoff = now - 60.0
        with self._lock:
            q = self._buckets[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please wait before retrying.",
                )
            q.append(now)


rate_limiter = SlidingWindowRateLimiter(settings.rate_limit_per_minute)


def enforce_rate_limit(request: Request) -> None:
    if request.url.path in {"/", "/api/v1/health", "/api/v1/ready", "/docs", "/openapi.json", "/redoc"}:
        return
    client_ip = request.client.host if request.client else "unknown"
    rate_limiter.check(f"ip:{client_ip}")
    if request.url.path in {"/api/v1/auth/recovery", "/api/v1/auth/reset", "/api/v1/account/verification"}:
        rate_limiter.check(f"account:{client_ip}", 10)
