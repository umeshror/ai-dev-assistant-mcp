import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any

from app.api.deps import LLMDep
from app.models.analysis import AnalysisResponse

logger = logging.getLogger(__name__)

router = APIRouter()

class AnalysisRequest(BaseModel):
    query: str = Field(..., example="Analyze this code for secrets.")
    context: Optional[Dict[str, Any]] = None

@router.get("/health")
async def health_check():
    return {"status": "healthy"}

@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_security(request: AnalysisRequest, llm: LLMDep):
    """
    Enterprise analysis endpoint with MCP tool-calling orchestration.
    """
    logger.info("Processing analysis request.")
    try:
        response = await llm.analyze(request.query, request.context)
        return response
    except Exception as e:
        logger.exception("Analysis failed.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
