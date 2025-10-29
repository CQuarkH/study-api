import os
from datetime import datetime
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse


async def http_exception_handler(request, exc: HTTPException):
    """Manejador para excepciones HTTP"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "status_code": exc.status_code,
            "message": exc.detail,
            "timestamp": datetime.utcnow().isoformat()
        }
    )


async def general_exception_handler(request, exc: Exception):
    """Manejador para excepciones generales"""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": True,
            "status_code": 500,
            "message": "Error interno del servidor",
            "detail": str(exc) if os.getenv("DEBUG", "false").lower() == "true" else None,
            "timestamp": datetime.utcnow().isoformat()
        }
    )