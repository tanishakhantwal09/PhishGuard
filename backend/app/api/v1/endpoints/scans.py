from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.scan import URLScanRequest, TextScanRequest, ScanResponse
from app.services.scan_service import ScanService
from app.core.dependencies import get_scan_service
from typing import List

router = APIRouter()

ALLOWED_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff")
ALLOWED_AUDIO_EXTS = (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm")

@router.post("/scan/url", response_model=ScanResponse)
def scan_url(
    payload: URLScanRequest,
    db: Session = Depends(get_db),
    scan_service: ScanService = Depends(get_scan_service)
):
    if not payload.url or not payload.url.strip():
        raise HTTPException(status_code=400, detail="Target URL cannot be empty.")
    try:
        return scan_service.analyze_url(payload.url.strip(), db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"URL scan failed: {str(e)}")

@router.post("/scan/screenshot", response_model=ScanResponse)
def scan_screenshot(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    scan_service: ScanService = Depends(get_scan_service)
):
    filename = file.filename or "screenshot.png"
    is_image = (
        (file.content_type and file.content_type.startswith("image/")) or
        filename.lower().endswith(ALLOWED_IMAGE_EXTS)
    )
    if not is_image:
        raise HTTPException(status_code=400, detail=f"Uploaded file is not a supported image ({', '.join(ALLOWED_IMAGE_EXTS)}).")

    content = file.file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")

    try:
        return scan_service.analyze_screenshot(filename, content, db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Screenshot classification failed: {str(e)}")

@router.post("/scan/text", response_model=ScanResponse)
def scan_text(
    payload: TextScanRequest,
    db: Session = Depends(get_db),
    scan_service: ScanService = Depends(get_scan_service)
):
    if not payload.text or not payload.text.strip():
        raise HTTPException(status_code=400, detail="Text message payload cannot be empty.")
    try:
        return scan_service.analyze_text(payload.text.strip(), db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Text analysis failed: {str(e)}")

@router.post("/scan/audio", response_model=ScanResponse)
def scan_audio(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    scan_service: ScanService = Depends(get_scan_service)
):
    filename = file.filename or "audio.wav"
    is_audio = (
        (file.content_type and file.content_type.startswith("audio/")) or
        filename.lower().endswith(ALLOWED_AUDIO_EXTS)
    )
    if not is_audio:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid audio format. Supported: {', '.join(ALLOWED_AUDIO_EXTS)}"
        )

    content = file.file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded audio file is empty.")

    try:
        return scan_service.analyze_audio(filename, content, db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Audio transcription & analysis failed: {str(e)}")

@router.get("/scans", response_model=List[ScanResponse])
def get_scans(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    scan_service: ScanService = Depends(get_scan_service)
):
    try:
        return scan_service.get_scan_history(db, skip=skip, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not retrieve scan history: {str(e)}")

@router.delete("/scans")
def clear_scans(
    db: Session = Depends(get_db),
    scan_service: ScanService = Depends(get_scan_service)
):
    try:
        return {"deleted": scan_service.clear_history(db)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not clear scan history: {str(e)}")
