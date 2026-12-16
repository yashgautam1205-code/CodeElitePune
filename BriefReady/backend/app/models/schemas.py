from typing import Any, Literal
from pydantic import BaseModel, Field


class AnalysisRequest(BaseModel):
    request_text: str = Field(..., min_length=1)
    locale: Literal["en"] = "en"
    project_id: str | None = None
    project_name: str | None = None


class Finding(BaseModel):
    id: str
    category: str
    statement: str
    source_quote: str
    start_offset: int
    end_offset: int
    explanation: str
    confidence: float


class VagueTerm(BaseModel):
    id: str
    phrase: str
    explanation: str
    why_needed: str
    suggested_question: str
    source_quote: str
    start_offset: int
    end_offset: int


class MissingItem(BaseModel):
    id: str
    category: str
    statement: str
    reason: str
    priority: str


class ChecklistItem(BaseModel):
    id: str
    name: str
    description: str
    status: str
    checked: bool = False
    source: str


class Question(BaseModel):
    id: str
    priority: str
    question: str
    reason: str
    related_finding: str | None = None


class AnalysisResponse(BaseModel):
    original_text: str
    project_id: str | None = None
    confirmed: list[Finding]
    unclear: list[Finding]
    missing: list[MissingItem]
    vague_terms: list[VagueTerm]
    draft_brief: dict[str, Any]
    checklist: list[ChecklistItem]
    questions: list[Question]
