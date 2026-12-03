import numpy as np
from sqlalchemy.orm import Session
from app.ml.feature_extractor import extract_url_features
from app.ml.ml_service import MLService
from app.db.models.scan import ScanRecord

def _sanitize_for_json(data):
    """
    Recursively converts numpy numbers and un-serializable objects into standard Python primitives.
    Prevents PostgreSQL JSON 'TypeError: Object of type int64 is not JSON serializable'.
    """
    if isinstance(data, dict):
        return {str(k): _sanitize_for_json(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [_sanitize_for_json(v) for v in data]
    elif isinstance(data, (np.integer, int)):
        return int(data)
    elif isinstance(data, (np.floating, float)):
        return float(data)
    elif isinstance(data, np.bool_):
        return bool(data)
    elif isinstance(data, np.ndarray):
        return [_sanitize_for_json(v) for v in data.tolist()]
    return data

class ScanService:
    def __init__(self, ml_service: MLService):
        self.ml_service = ml_service

    def _determine_risk(self, prob: float) -> str:
        # MEDIUM starts at 0.5, the same cut-off as the Phishing verdict
        if prob >= 0.75:
            return "HIGH"
        if prob >= 0.5:
            return "MEDIUM"
        return "LOW"

    def analyze_url(self, url: str, db: Session) -> ScanRecord:
        feature_df = extract_url_features(url, self.ml_service.feature_order)
        raw_features = feature_df.to_dict(orient="records")[0]
        clean_features = _sanitize_for_json(raw_features)
        
        ml_result = self.ml_service.predict_url(feature_df)
        clean_explanation = _sanitize_for_json(ml_result.get("shap_attributions", {}))

        prob = float(ml_result["phishing_probability"])
        confidence = float(ml_result["confidence"])

        record = ScanRecord(
            scan_type="URL",
            input_value=url,
            verdict=ml_result["prediction"],
            phishing_probability=prob,
            confidence=confidence,
            risk_level=self._determine_risk(prob),
            features=clean_features,
            explanation=clean_explanation,
            model_version="RandomForest-100Trees"
        )
        try:
            db.add(record)
            db.commit()
            db.refresh(record)
            return record
        except Exception:
            db.rollback()
            raise

    def analyze_screenshot(self, filename: str, image_bytes: bytes, db: Session) -> ScanRecord:
        ml_result = self.ml_service.predict_screenshot(image_bytes)

        prob = float(ml_result["phishing_probability"])
        confidence = float(ml_result["confidence"])

        record = ScanRecord(
            scan_type="SCREENSHOT",
            input_value=filename,
            verdict=ml_result["prediction"],
            phishing_probability=prob,
            confidence=confidence,
            risk_level=self._determine_risk(prob),
            features={"file_size_bytes": len(image_bytes), "file_name": filename},
            explanation={},
            model_version="MobileNetV2-ImageNet"
        )
        try:
            db.add(record)
            db.commit()
            db.refresh(record)
            return record
        except Exception:
            db.rollback()
            raise

    def analyze_text(self, text: str, db: Session) -> ScanRecord:
        ml_result = self.ml_service.predict_text(text)

        prob = float(ml_result["phishing_probability"])
        confidence = float(ml_result["confidence"])
        clean_explanation = _sanitize_for_json(ml_result.get("explanation", {}))

        record = ScanRecord(
            scan_type="TEXT",
            input_value=text[:150] + "..." if len(text) > 150 else text,
            verdict=ml_result["prediction"],
            phishing_probability=prob,
            confidence=confidence,
            risk_level=self._determine_risk(prob),
            features={"full_text_length": len(text), "character_count": len(text)},
            explanation=clean_explanation,
            model_version="TFIDF-LogisticRegression"
        )
        try:
            db.add(record)
            db.commit()
            db.refresh(record)
            return record
        except Exception:
            db.rollback()
            raise

    def analyze_audio(self, filename: str, audio_bytes: bytes, db: Session) -> ScanRecord:
        ml_result = self.ml_service.predict_audio(audio_bytes)

        prob = float(ml_result["phishing_probability"])
        confidence = float(ml_result["confidence"])
        clean_explanation = _sanitize_for_json(ml_result.get("explanation", {}))

        record = ScanRecord(
            scan_type="AUDIO",
            input_value=filename,
            verdict=ml_result["prediction"],
            phishing_probability=prob,
            confidence=confidence,
            risk_level=self._determine_risk(prob),
            features={
                "transcript": ml_result.get("transcript", ""),
                "file_size_bytes": len(audio_bytes),
                "file_name": filename
            },
            explanation=clean_explanation,
            model_version="WhisperBase-TFIDF-LR"
        )
        try:
            db.add(record)
            db.commit()
            db.refresh(record)
            return record
        except Exception:
            db.rollback()
            raise

    def get_scan_history(self, db: Session, skip: int = 0, limit: int = 20):
        return db.query(ScanRecord).order_by(ScanRecord.created_at.desc()).offset(skip).limit(limit).all()

    def clear_history(self, db: Session) -> int:
        try:
            deleted = db.query(ScanRecord).delete(synchronize_session=False)
            db.commit()
            return deleted
        except Exception:
            db.rollback()
            raise
