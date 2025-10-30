from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import datetime


class StudyPlanRequest(BaseModel):
    """Esquema de solicitud para generar un plan de estudio"""
    topics: List[str] = Field(..., min_items=1,
                              description="Lista de temas a cubrir")
    total_weeks: int = Field(..., ge=1, le=52,
                             description="Número total de semanas del plan")
    weekly_hours: float = Field(..., ge=0.5, le=168,
                                description="Horas de dedicación semanal")
    start_date: str = Field(...,
                            description="Fecha de inicio en formato YYYY-MM-DD")
    blocked_weeks: Optional[List[int]] = Field(
        default=[], description="Semanas bloqueadas (vacaciones, etc.)")
    milestones: Optional[List[str]] = Field(
        default=[], description="Hitos o evaluaciones importantes")

    @validator('start_date')
    def validate_date_format(cls, v):
        try:
            datetime.strptime(v, '%Y-%m-%d')
            return v
        except ValueError:
            raise ValueError('La fecha debe estar en formato YYYY-MM-DD')

    @validator('topics')
    def validate_topics_not_empty(cls, v):
        if any(not topic.strip() for topic in v):
            raise ValueError('Los temas no pueden estar vacíos')
        return v

    class Config:
        schema_extra = {
            "example": {
                "topics": ["Introducción a APIs", "REST", "Autenticación JWT", "Testing"],
                "total_weeks": 4,
                "weekly_hours": 10,
                "start_date": "2024-02-01",
                "blocked_weeks": [],
                "milestones": ["Examen parcial semana 2"]
            }
        }


class ActivitySchema(BaseModel):
    """Esquema para una actividad dentro de una semana"""
    type: str = Field(...,
                      description="Tipo de actividad: theory, practice, review, assessment")
    description: str
    estimated_hours: float = Field(..., ge=0)
    resources: List[str] = Field(default=[])


class WeekSchema(BaseModel):
    """Esquema para una semana del plan de estudio"""
    week_number: int
    date_range: str
    total_hours: float
    topics: List[str]
    objectives: List[str]
    activities: List[ActivitySchema]
    milestones: List[str] = Field(default=[])


class SummarySchema(BaseModel):
    """Resumen del plan de estudio"""
    total_weeks: int
    total_hours: float
    topics_covered: int
    topics_missed: int
    review_sessions: int
    assessment_sessions: int


class TopicCoverageSchema(BaseModel):
    """Esquema de cobertura de temas"""
    covered: List[str]
    pending: List[str]
    coverage_percentage: float


class MetadataSchema(BaseModel):
    """Metadatos de la respuesta"""
    origin: str = "llm"
    generation_date: str
    version: str = "1.0"
    parameters_used: dict


class StudyPlanSchema(BaseModel):
    """Esquema del plan de estudio completo"""
    summary: SummarySchema
    weeks: List[WeekSchema]


class StudyPlanResponse(BaseModel):
    """Esquema de respuesta completo"""
    metadata: MetadataSchema
    study_plan: StudyPlanSchema
    topic_coverage: TopicCoverageSchema


class HealthResponse(BaseModel):
    """Esquema de respuesta del endpoint de salud"""
    status: str
    timestamp: str
    llm_status: str
    llm_details: Optional[dict] = None
