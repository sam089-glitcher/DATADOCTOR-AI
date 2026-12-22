from contextlib import asynccontextmanager
import json
import logging
from time import perf_counter
from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api.router import api_router
from app.core.config import settings
from app.core.database import Base, engine
from app.core.security import enforce_rate_limit
from app.core.storage import cleanup_temp_files, get_storage
from app.models import entities  # noqa: F401

logger = logging.getLogger("uvicorn.error.datadoctor")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure DB tables exist (idempotent alongside Alembic migrations) and private storage root exists
    if settings.environment != "production":
        Base.metadata.create_all(bind=engine)
    get_storage()
    cleanup_temp_files()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Production-oriented dataset quality, imbalance, fairness, ML bias/variance diagnostics and optimization API",
    lifespan=lifespan,
    dependencies=[Depends(enforce_rate_limit)],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-DD-Browser", "X-Workspace-Id"],
    expose_headers=["Content-Disposition"],
)


@app.middleware("http")
async def request_log(request: Request, call_next):
    started = perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:
        # Handle before server exception logging can include parameters or records.
        response = await safe_global_exception_handler(request, exc)
    if response.status_code >= 500:
        from app.api.platform import errors
        errors[str(response.status_code)] += 1
    route = request.scope.get("route")
    logger.info(json.dumps({"method": request.method, "route": getattr(route, "path", "unmatched"),
                            "status": response.status_code, "ms": round((perf_counter() - started) * 1000)}))
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, exc: RequestValidationError):
    # Pydantic errors can contain full submitted input, including passwords.
    fields = sorted({".".join(map(str, e["loc"])) for e in exc.errors()})
    return JSONResponse(status_code=422, content={"detail": "Check these fields: " + ", ".join(fields)})


@app.exception_handler(Exception)
async def safe_global_exception_handler(_request: Request, exc: Exception):
    logger.error("Unhandled server exception: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred. Please check server logs or retry."},
    )


app.include_router(api_router)


@app.get("/", tags=["system"])
def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/api/v1/health",
    }
