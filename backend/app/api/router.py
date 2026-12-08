from fastapi import APIRouter
from app.api import analysis, auth, datasets, diagnostics, jobs, optimization, reports

api_router = APIRouter(prefix="/api/v1")


@api_router.get("/health", tags=["system"])
def health():
    return {"status": "ok", "service": "DataDoctor AI API"}


api_router.include_router(auth.router)
api_router.include_router(datasets.router)
api_router.include_router(analysis.router)
api_router.include_router(diagnostics.router)
api_router.include_router(optimization.router)
api_router.include_router(reports.router)
api_router.include_router(jobs.router)
