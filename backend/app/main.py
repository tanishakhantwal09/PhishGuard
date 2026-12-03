import sys
from pathlib import Path

# Ensure backend root is on sys.path so 'app' modules resolve cleanly regardless of invocation directory
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.ml.ml_service import MLService
from app.api.v1.router import api_router
from app.db.session import engine, Base
from app.db.models.scan import ScanRecord

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("⏳ Initializing database tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print("✅ Database tables verified.")
    except Exception as e:
        print(f"⚠️ Warning: Could not connect to database on startup ({e}). Tables will be verified when connection is available.")

    print(f"⏳ Warming up ML models in memory...")
    print(f"   - RF Model: {settings.RF_MODEL_PATH}")
    print(f"   - Feature Order: {settings.FEATURE_ORDER_PATH}")
    print(f"   - MobileNet: {settings.MOBILENET_PATH}")

    app.state.ml_service = MLService(
        rf_path=settings.RF_MODEL_PATH,
        feature_order_path=settings.FEATURE_ORDER_PATH,
        mobilenet_path=settings.MOBILENET_PATH
    )
    print("🚀 Models ready in memory.")
    yield
    print("🛑 PhishGuard API shutting down...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
    description="Multi-Vector Phishing Threat Detection and Analysis Engine"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/health", tags=["Health"])
def health():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION
    }