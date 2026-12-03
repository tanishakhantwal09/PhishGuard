from sqlalchemy import Column, Integer, String, Float, DateTime, JSON
from datetime import datetime
from app.db.session import Base

class ScanRecord(Base):
    __tablename__ = "scans"

    id = Column(Integer, primary_key=True, index=True)
    scan_type = Column(String(20), nullable=False)          # "URL", "SCREENSHOT", "TEXT", "AUDIO"
    input_value = Column(String(2048), nullable=False)       # Target string, filename, or summary
    verdict = Column(String(20), nullable=False)             # "Phishing" or "Legitimate"
    phishing_probability = Column(Float, nullable=False)     # 0.0 - 1.0
    confidence = Column(Float, nullable=False)               # 0.0 - 100.0
    risk_level = Column(String(20), default="UNKNOWN")       # "LOW", "MEDIUM", "HIGH"
    
    # Structured telemetry stored as JSON
    features = Column(JSON, nullable=True)
    explanation = Column(JSON, nullable=True)                # SHAP attributions or text highlights
    
    # Versioning metadata
    model_version = Column(String(50), default="RandomForest-100Trees")
    created_at = Column(DateTime, default=datetime.utcnow)