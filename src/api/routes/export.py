from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
from src.services.pdf_service import pdf_service
import os

router = APIRouter()

class PDFRequest(BaseModel):
    user_id: str
    cv_data: Dict[str, Any] # Structure matching the Jinja2 template keys

@router.post("/pdf")
async def generate_pdf(payload: PDFRequest):
    """
    Generate a PDF from structured CV data using LaTeX and return the file bytes.
    """
    try:
        # Generate the PDF
        pdf_path = pdf_service.generate_pdf(payload.cv_data, output_filename=f"{payload.user_id}_cv.pdf")
        
        # Return the file directly so the Backend API Gateway handles storage/delivery
        # We use a background task to clean up the file after sending, or rely on OS temp cleanup
        return FileResponse(
            path=pdf_path,
            filename=f"cv_{payload.user_id}.pdf",
            media_type="application/pdf"
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"PDF Generation Failed: {str(e)}")
