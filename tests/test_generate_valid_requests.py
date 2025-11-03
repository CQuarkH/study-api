# tests/test_generate_valid_requests.py
import pytest

# Marcamos todas las pruebas en este archivo para que usen anyio (asyncio)
pytestmark = pytest.mark.anyio

@pytest.fixture
def valid_payload():
    """Payload válido para las pruebas de happy path."""
    return {
        "topics": ["Introducción a FastAPI", "Modelos Pydantic", "Rutas y Operaciones"],
        "total_weeks": 4,
        "weekly_hours": 10.0,
        "start_date": "2025-01-01",
        "blocked_weeks": [2],
        "milestones": ["Proyecto final"]
    }


async def test_generate_plan_happy_path_returns_200(async_client, valid_payload):
    """
    Tarea: Responde 2xx con esquema correcto.
    """
    resp = await async_client.post("/generate-plan", json=valid_payload)
    
    # 1. Tarea: Responde 2xx (específicamente 200 OK)
    assert resp.status_code == 200, f"Esperado 200, recibido {resp.status_code}"
    
    data = resp.json()
    
    # 2. Tarea: Esquema correcto (Validación de alto nivel)
    assert "metadata" in data
    assert "study_plan" in data
    assert "topic_coverage" in data
    
    # Validar metadata
    assert data["metadata"]["parameters_used"]["total_weeks"] == valid_payload["total_weeks"]
    
    # Validar topic_coverage (el mock en conftest.py devuelve 100%)
    assert data["topic_coverage"]["coverage_percentage"] == 100.0
    assert len(data["topic_coverage"]["pending"]) == 0
    assert len(data["topic_coverage"]["covered"]) == len(valid_payload["topics"])

    # Validar study_plan
    assert "summary" in data["study_plan"]
    assert "weeks" in data["study_plan"]


async def test_generate_plan_validations(async_client, valid_payload):
    """
    Tareas: Validaciones de coherencia del plan (semanas, actividades, horas, repasos).
    """
    resp = await async_client.post("/generate-plan", json=valid_payload)
    assert resp.status_code == 200
    data = resp.json()
    study_plan = data["study_plan"]
    
    # 1. Tarea: Cantidad de semanas = solicitadas
    assert study_plan["summary"]["total_weeks"] == valid_payload["total_weeks"]
    assert len(study_plan["weeks"]) == valid_payload["total_weeks"]

    # 2. Tarea: Actividades no vacías
    # 3. Tarea: Carga semanal respeta dedicación ±25%
    
    weekly_hours_requested = valid_payload["weekly_hours"]
    # El mock en conftest.py devuelve total_hours = weekly_hours
    # por lo que este rango (7.5 a 12.5) es correcto para 10 horas.
    min_hours = weekly_hours_requested * 0.75
    max_hours = weekly_hours_requested * 1.25

    for week in study_plan["weeks"]:
        # Actividades no vacías (el mock asegura al menos 1)
        assert "activities" in week
        assert len(week["activities"]) > 0
        
        # Carga semanal respeta dedicación (el mock la clava en 10.0)
        assert "total_hours" in week
        assert min_hours <= week["total_hours"] <= max_hours

    # 4. Tarea: Existe repaso/evaluación
    # El mock en conftest.py calcula esto en el resumen.
    # Lo validamos ahí.
    summary = study_plan["summary"]
    has_review = summary.get("review_sessions", 0) > 0
    has_assessment = summary.get("assessment_sessions", 0) > 0
    
    assert has_review or has_assessment, "El plan debe incluir repasos o evaluaciones"