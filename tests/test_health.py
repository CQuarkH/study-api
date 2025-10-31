# tests/test_health.py
import pytest

@pytest.mark.anyio
async def test_health_endpoint_returns_200_and_llm_status(async_client):
    resp = await async_client.get("/health")
    assert resp.status_code == 200, f"Esperado 200, recibido {resp.status_code}"
    data = resp.json()
    assert "status" in data
    assert "timestamp" in data
    assert "llm_status" in data
    assert "llm_details" in data
    llm_details = data["llm_details"]
    assert "connected" in llm_details
    # Nuestro parche devuelve True
    assert llm_details["connected"] is True
    assert "message" in llm_details

