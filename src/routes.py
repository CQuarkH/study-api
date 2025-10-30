from fastapi import APIRouter, HTTPException, status
from datetime import datetime
import importlib

from src.schemas import StudyPlanRequest, StudyPlanResponse, HealthResponse, MetadataSchema
from src.services import check_llm_connection

router = APIRouter()


@router.get("/", tags=["Root"])
async def root():
    """Endpoint raíz con información básica de la API"""
    return {
        "service": "Study Plan Generator API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "generate_plan": "/generate-plan (POST)",
            "docs": "/docs"
        }
    }


@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """
    Endpoint de salud que verifica el estado de la API y la conexión con el LLM

    Returns:
        HealthResponse: Estado de la API y del servicio LLM
    """
    llm_status_info = await check_llm_connection()

    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat(),
        llm_status=llm_status_info["status"],
        llm_details={
            "connected": llm_status_info["connected"],
            "message": llm_status_info["message"]
        }
    )


@router.post(
    "/generate-plan",
    response_model=StudyPlanResponse,
    status_code=status.HTTP_200_OK,
    tags=["Study Plan"]
)
async def generate_study_plan(request: StudyPlanRequest):
    """
    Genera un plan de estudio personalizado basado en los parámetros proporcionados

    Args:
        request: Parámetros del plan de estudio

    Returns:
        StudyPlanResponse: Plan de estudio estructurado por semanas

    Raises:
        HTTPException: 400 si los parámetros son inválidos
        HTTPException: 500 si hay error en la generación
        HTTPException: 503 si el servicio LLM no está disponible
    """

    llm_status = await check_llm_connection()
    if not llm_status["connected"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Servicio LLM no disponible: {llm_status['message']}"
        )

    if request.total_weeks < len(request.topics) / 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Semanas insuficientes para cubrir {len(request.topics)} temas. Se recomienda al menos {
                len(request.topics) // 5 + 1} semanas"
        )

    blocked_weeks = request.blocked_weeks or []
    if len(blocked_weeks) >= request.total_weeks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pueden bloquear todas las semanas del plan"
        )

    try:
        llm_service_module = importlib.import_module("src.llm_service")
        generate_study_plan_with_llm = getattr(
            llm_service_module, "generate_study_plan_with_llm")
    except ImportError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al cargar el servicio LLM: {str(e)}"
        )

    try:
        llm_response = await generate_study_plan_with_llm(
            topics=request.topics,
            total_weeks=request.total_weeks,
            weekly_hours=request.weekly_hours,
            start_date=request.start_date,
            blocked_weeks=request.blocked_weeks,
            milestones=request.milestones
        )

        metadata = MetadataSchema(
            generation_date=datetime.utcnow().isoformat(),
            parameters_used={
                "topics": request.topics,
                "total_weeks": request.total_weeks,
                "weekly_hours": request.weekly_hours,
                "start_date": request.start_date,
                "blocked_weeks": request.blocked_weeks,
                "milestones": request.milestones
            }
        )

        return StudyPlanResponse(
            metadata=metadata,
            study_plan=llm_response,
            topic_coverage=llm_response["topic_coverage"]
        )

    except Exception as e:
        if "API key" in str(e):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Servicio LLM no configurado correctamente"
            )
        elif "timeout" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="Timeout al generar el plan de estudio"
            )
        elif "JSON" in str(e):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Error al procesar la respuesta del LLM"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error interno al generar el plan: {str(e)}"
            )
