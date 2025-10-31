# tests/test_generate_invalid_requests.py
import pytest

@pytest.mark.anyio
async def test_generate_plan_missing_body_returns_4xx(async_client):
    # En FastAPI, body faltante o inválido → 4xx (usualmente 422)
    resp = await async_client.post("/generate-plan", json={})
    assert 400 <= resp.status_code < 500, f"Esperado 4xx, recibido {resp.status_code}"
    data = resp.json()
    # Aceptar tanto el schema default (detail) como el handler personalizado (message)
    assert "detail" in data or "message" in data

@pytest.mark.anyio
async def test_generate_plan_invalid_schema_returns_4xx(async_client):
    # Campos con tipos incorrectos (topics debería ser lista)
    bad_payload = {
        "topics": "esto no es una lista",
        "total_weeks": "diez",
        "weekly_hours": "cinco",
        "start_date": "2025-01-01"  # formato correcto pero tipos erróneos en otros campos
    }
    resp = await async_client.post("/generate-plan", json=bad_payload)
    assert 400 <= resp.status_code < 500, f"Esperado 4xx, recibido {resp.status_code}"
    data = resp.json()
    assert "detail" in data or "message" in data

@pytest.mark.anyio
async def test_generate_plan_invalid_parameters_returns_400_if_weeks_insufficient(async_client):
    # Aquí intentamos forzar la validación de negocio que devuelve 400
    topics = [f"tema{i}" for i in range(10)]  # 10 temas
    payload = {
        "topics": topics,
        "total_weeks": 1,   # claramente insuficiente según la lógica del endpoint
        "weekly_hours": 2,
        "start_date": "2025-01-01",
        "blocked_weeks": [],
        "milestones": []
    }
    resp = await async_client.post("/generate-plan", json=payload)
    # Según el router, este caso debe devolver 400 Bad Request (validación de negocio)
    assert resp.status_code == 400, f"Esperado 400 por semanas insuficientes, recibido {resp.status_code}"
    data = resp.json()
    # Aceptamos tanto key 'detail' como 'message' (según manejo de errores)
    assert "detail" in data or "message" in data
    message_text = (data.get("detail") or data.get("message") or "").lower()
    assert ("semanas insuficientes" in message_text) or ("insuficient" in message_text)


