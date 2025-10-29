from fastapi import APIRouter, HTTPException, status
from datetime import datetime

from src.schemas import StudyPlanRequest, StudyPlanResponse, HealthResponse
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
    
    # Verificar que el LLM esté disponible
    llm_status = await check_llm_connection()
    if not llm_status["connected"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Servicio LLM no disponible: {llm_status['message']}"
        )
    
    # Validaciones adicionales de negocio
    if request.total_weeks < len(request.topics) / 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Semanas insuficientes para cubrir {len(request.topics)} temas. Se recomienda al menos {len(request.topics) // 5 + 1} semanas"
        )
    
    if len(request.blocked_weeks) >= request.total_weeks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pueden bloquear todas las semanas del plan"
        )
    
    # TODO: LLM DEL BENJA
    
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint en desarrollo. La integración con LLM aún no está implementada."
    )