# tests/conftest.py
import pytest
from httpx import AsyncClient, ASGITransport
from src import main as app_module

@pytest.fixture
def anyio_backend():
    return "asyncio"

@pytest.fixture(autouse=True)
def patch_llm(monkeypatch):
    """
    Parchea check_llm_connection para que siempre diga conectado
    y parchea generate_study_plan_with_llm con una respuesta mock.
    Se aplica automáticamente en todos los tests (autouse).
    """
    async def fake_check_llm():
        return {"connected": True, "status": "ok", "message": "Mocked LLM connected"}

    async def fake_generate_study_plan_with_llm(
        topics, total_weeks, weekly_hours, start_date=None, blocked_weeks=None, milestones=None
    ):
        # Respuesta de ejemplo simple: plan por semanas con cobertura de topics
        weeks = []
        topics = list(topics or [])
        for i in range(1, total_weeks + 1):
            weeks.append({
                "week_number": i,
                "date_range": "",  # la ruta puede poblarlo si lo desea
                "total_hours": weekly_hours or 0,
                "topics": [topics[(i-1) % len(topics)]] if topics else [],
                "objectives": [f"Objetivo semana {i}"],
                "activities": [
                    {
                        "type": "theory",
                        "description": f"Leer sobre {topics[(i-1) % len(topics)]}" if topics else "Repaso",
                        "estimated_hours": max(0.5, (weekly_hours or 1) / 2),
                        "resources": []
                    }
                ],
                "milestones": []
            })

        topic_coverage = {
            "covered": topics,
            "pending": [],
            "coverage_percentage": 100.0 if topics else 0.0
        }

        return {
            "summary": {
                "total_weeks": total_weeks,
                "total_hours": (weekly_hours or 0) * total_weeks,
                "topics_covered": len(topics),
                "topics_missed": 0,
                "review_sessions": max(1, total_weeks // 4),
                "assessment_sessions": max(1, total_weeks // 6)
            },
            "weeks": weeks,
            "topic_coverage": topic_coverage
        }

    # Patch en el módulo de servicios (por si se invoca directamente)
    monkeypatch.setattr("src.services.check_llm_connection", fake_check_llm, raising=False)
    # Patch en el módulo de rutas: /health usa la referencia importada en src.routes
    monkeypatch.setattr("src.routes.check_llm_connection", fake_check_llm, raising=False)

    # Parchear la función del LLM si se importa dinámicamente
    monkeypatch.setattr(
        "src.llm_service.generate_study_plan_with_llm",
        fake_generate_study_plan_with_llm,
        raising=False
    )

@pytest.fixture
async def async_client():
    """
    Cliente httpx AsyncClient usando la app ASGI (importada de src.main)
    Usamos ASGITransport para compatibilidad con distintas versiones de httpx.
    """
    transport = ASGITransport(app=app_module.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


