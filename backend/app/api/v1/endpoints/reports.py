from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.schemas.scan import ScanResponse
from app.ml.report_generator import generate_pdf_report

router = APIRouter()

@router.post("/report/pdf")
def download_report(scan_data: ScanResponse):
    try:
        pdf_buffer = generate_pdf_report(scan_data.model_dump())
        filename = f"phishguard_report_{scan_data.id}.pdf"
        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF Error: {str(e)}")