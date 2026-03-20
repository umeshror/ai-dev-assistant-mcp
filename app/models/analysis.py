from typing import List, Optional
from pydantic import BaseModel, Field

class AnalysisResponse(BaseModel):
    """Validated structured response for security analysis."""
    violations: List[str] = Field(default_factory=list)
    vulnerabilities: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    incident_matches: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)

class ErrorDetail(BaseModel):
    """Standard error response format."""
    detail: str
    error_code: str
