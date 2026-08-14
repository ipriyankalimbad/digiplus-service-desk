from pydantic import BaseModel, Field, ConfigDict
from pydantic import field_validator
from typing import Optional, List, Any
from datetime import datetime
from enum import Enum


class IncidentStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"


class Priority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class Category(str, Enum):
    NETWORK = "NETWORK"
    SOFTWARE = "SOFTWARE"
    HARDWARE = "HARDWARE"
    DATABASE = "DATABASE"
    SECURITY = "SECURITY"
    ACCESS = "ACCESS"
    EMAIL = "EMAIL"
    OTHER = "OTHER"


class AIAnalysis(BaseModel):
    summary: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[str] = None
    likely_cause: Optional[str] = None
    confidence: Optional[float] = None
    investigation_steps: Optional[List[str]] = None
    suggested_resolution: Optional[str] = None


class IncidentBase(BaseModel):
    title: str = Field(..., max_length=200)
    description: str = Field(..., max_length=5000)
    priority: Optional[Priority] = Priority.MEDIUM
    category: Optional[Category] = Category.OTHER

    @field_validator("title")
    def title_not_blank(cls, v: str) -> str:
        if v is None:
            raise ValueError("title is required")
        s = v.strip()
        if not s:
            raise ValueError("title must not be empty or whitespace")
        return s

    @field_validator("description")
    def description_not_blank(cls, v: str) -> str:
        if v is None:
            raise ValueError("description is required")
        s = v.strip()
        if not s:
            raise ValueError("description must not be empty or whitespace")
        return s


class IncidentCreate(IncidentBase):
    pass


class IncidentUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = Field(None, max_length=5000)
    priority: Optional[Priority] = None
    category: Optional[Category] = None
    status: Optional[IncidentStatus] = None
    resolution: Optional[str] = None

    @field_validator("title")
    def title_strip(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.strip()
        if not s:
            raise ValueError("title must not be empty or whitespace")
        return s

    @field_validator("description")
    def description_strip(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.strip()
        if not s:
            raise ValueError("description must not be empty or whitespace")
        return s


class IncidentOut(IncidentBase):
    id: int
    incident_number: str
    status: IncidentStatus
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime]
    resolution: Optional[str]
    ai_analysis: Optional[Any]
    ai_generated_summary: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class KnowledgeArticleBase(BaseModel):
    title: str
    content: str
    category: Category
    source: Optional[str] = None


class KnowledgeArticleOut(KnowledgeArticleBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KnowledgeResult(BaseModel):
    id: int
    title: str
    category: Category
    source: Optional[str]
    similarity_score: float


class AnalysisResponse(BaseModel):
    incident_id: int
    analysis: AIAnalysis
    relevant_knowledge: List[KnowledgeResult]
    cached: bool = False

