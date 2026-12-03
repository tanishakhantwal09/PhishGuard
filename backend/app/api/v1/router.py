from fastapi import APIRouter
from app.api.v1.endpoints import scans, reports

api_router = APIRouter()
api_router.include_router(scans.router, tags=["Scans"])
api_router.include_router(reports.router, tags=["Reports"])