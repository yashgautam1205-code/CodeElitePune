from fastapi import APIRouter, HTTPException
from ..models.schemas import AnalysisRequest, AnalysisResponse
from ..services.analysis_service import AnalysisService

router = APIRouter(prefix="/api")
service = AnalysisService()


@router.get("/health")
def health():
    return {"status": "ok", "service": "BriefReady API"}


@router.post("/analyse", response_model=AnalysisResponse)
def analyse(payload: AnalysisRequest):
    text = payload.request_text
    if not text or not text.strip():
        raise HTTPException(status_code=422, detail="Request text cannot be empty or whitespace.")
    if len(text) > 10000:
        raise HTTPException(status_code=413, detail="Request text exceeds the 10,000 character limit.")
    return service.analyze(text)
