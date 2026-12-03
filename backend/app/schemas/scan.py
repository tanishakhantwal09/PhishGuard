from pydantic import BaseModel, Field, field_serializer
from typing import Optional, Dict, Any
from datetime import datetime, timezone

class URLScanRequest(BaseModel):
    url: str = Field(..., min_length=4, example="https://google.com")

class TextScanRequest(BaseModel):
    text: str = Field(..., min_length=3, example="URGENT! Your account has been locked. Verify here: ...")

class ScanResponse(BaseModel):
    id: int
    scan_type: str
    input_value: str
    verdict: str
    phishing_probability: float
    confidence: float
    risk_level: str
    features: Optional[Dict[str, Any]] = None
    explanation: Optional[Dict[str, Any]] = None
    model_version: str
    created_at: datetime

    @field_serializer("created_at", when_used="json")
    def serialize_created_at(self, value: datetime) -> str:
        # The database stores UTC without a timezone, so mark it as UTC with "Z"
        if value.tzinfo is not None:
            value = value.astimezone(timezone.utc).replace(tzinfo=None)
        return value.isoformat() + "Z"

    class Config:
        from_attributes = True