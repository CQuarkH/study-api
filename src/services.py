import os
import httpx


async def check_llm_connection() -> dict:
    """
    Verifica la conexión con el servicio LLM de OpenRouter
    
    Returns:
        dict: Estado de la conexión con detalles
    """
    api_key = os.getenv("OPENROUTER_API_KEY")
    
    if not api_key:
        return {
            "status": "error",
            "message": "API key no configurada",
            "connected": False
        }
    
    try:
        async with httpx.AsyncClient() as client:
            # Intenta hacer una petición simple para verificar conectividad
            response = await client.get(
                "https://openrouter.ai/api/v1/models",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "HTTP-Referer": os.getenv("APP_URL", "http://localhost:8000"),
                    "X-Title": "Study Plan Generator"
                },
                timeout=10.0
            )
            
            if response.status_code == 200:
                return {
                    "status": "operational",
                    "message": "Conexión exitosa con OpenRouter",
                    "connected": True,
                    "models_available": True
                }
            else:
                return {
                    "status": "degraded",
                    "message": f"Respuesta inesperada: {response.status_code}",
                    "connected": False
                }
                
    except httpx.TimeoutException:
        return {
            "status": "error",
            "message": "Timeout al conectar con OpenRouter",
            "connected": False
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Error de conexión: {str(e)}",
            "connected": False
        }


# TODO: LLM DEL BENJA AQUÍ