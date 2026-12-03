import os
from pathlib import Path

# Base directories
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ROOT_DIR = BACKEND_DIR.parent

def _resolve_model_path(env_var_name: str, primary_filename: str, fallback_filename: str = None) -> str:
    # 1. Environment variable
    env_val = os.getenv(env_var_name)
    if env_val and Path(env_val).exists():
        return env_val
    if env_val and fallback_filename:
        alt_path = Path(env_val).parent / fallback_filename
        if alt_path.exists():
            return str(alt_path)

    # 2. Candidate directories
    search_dirs = [
        ROOT_DIR,
        BACKEND_DIR,
        ROOT_DIR / "models",
        BACKEND_DIR / "models",
        Path.cwd(),
    ]
    for d in search_dirs:
        primary_path = d / primary_filename
        if primary_path.exists():
            return str(primary_path)
        if fallback_filename:
            fallback_path = d / fallback_filename
            if fallback_path.exists():
                return str(fallback_path)

    # 3. Default to root directory primary file path
    return str(ROOT_DIR / primary_filename)

class Settings:
    PROJECT_NAME: str = "PhishGuard API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgrespassword@localhost:5432/phishguard"
    )

    # Model paths - accepts both random_forest_model.pkl and rf_model.pkl
    RF_MODEL_PATH: str = _resolve_model_path("RF_MODEL_PATH", "random_forest_model.pkl", "rf_model.pkl")
    FEATURE_ORDER_PATH: str = _resolve_model_path("FEATURE_ORDER_PATH", "feature_order.pkl")
    MOBILENET_PATH: str = _resolve_model_path("MOBILENET_PATH", "mobilenetv2_phishing.pth")
    TEXT_MODEL_PATH: str = _resolve_model_path("TEXT_MODEL_PATH", "text_model.pkl")

settings = Settings()