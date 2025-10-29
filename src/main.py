"""
Study Plan Generator API - Punto de entrada principal
"""
import os
import uvicorn
from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv

from src.routes import router
from src.error_handlers import http_exception_handler, general_exception_handler

# Cargar variables de entorno
load_dotenv()

# Crear instancia de FastAPI
app = FastAPI(
    title="Study Plan Generator API",
    description="API para generar planes de estudio personalizados usando LLM",
    version="1.0.0"
)

# Registrar manejadores de errores
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# Registrar rutas
app.include_router(router)


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    uvicorn.run(
        "src.main:app",
        host=host,
        port=port,
        reload=os.getenv("DEBUG", "false").lower() == "true"
    )