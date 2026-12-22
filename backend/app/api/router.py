from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from app.core.config import settings
from app.core.database import engine
from app.core.storage import get_storage
from app.api import executive, demo, platform, predictions, notifications, accounts, billing, monitoring, workspaces, analysis, auth, datasets, diagnostics, jobs, optimization, reports

api_router = APIRouter(prefix="/api/v1")


@api_router.get("/health", tags=["system"])
def health():
    return {"status": "ok", "service": "DataDoctor AI API"}


@api_router.get("/ready", tags=["system"])
def readiness():
    try:
        with engine.connect() as db:
            db.execute(text("SELECT organization_id FROM subscriptions LIMIT 1"))
            if settings.environment == "production":
                if db.scalar(text("SELECT version_num FROM alembic_version")) != "0010_operations":
                    raise RuntimeError("Migration pending")
        if settings.use_celery:
            from redis import Redis
            with Redis.from_url(settings.celery_broker_url, socket_timeout=2, socket_connect_timeout=2) as broker:
                broker.ping()
        get_storage().check_ready()
    except Exception:
        raise HTTPException(503, "Database, broker or private storage is unavailable.") from None
    return {"status": "ready"}


api_router.include_router(auth.router)
api_router.include_router(accounts.router)
api_router.include_router(notifications.router)
api_router.include_router(predictions.router)
api_router.include_router(platform.router)
api_router.include_router(demo.router)
api_router.include_router(executive.router)
api_router.include_router(billing.router)
api_router.include_router(workspaces.router)
api_router.include_router(datasets.router)
api_router.include_router(analysis.router)
api_router.include_router(diagnostics.router)
api_router.include_router(optimization.router)
api_router.include_router(reports.router)
api_router.include_router(jobs.router)
api_router.include_router(monitoring.router)
