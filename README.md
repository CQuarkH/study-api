# Study Plan Generator API

API para generar planes de estudio personalizados usando LLM.

Esta API recibe una lista de temas, la duración deseada y la dedicación semanal, y utiliza un LLM (a través de OpenRouter) para generar un plan de estudio estructurado por semanas, incluyendo objetivos, actividades y cobertura de temas.

## Características

* Generación de planes de estudio dinámicos.
* Validación de entradas con Pydantic.
* Integración con OpenRouter para acceso a LLM.
* Endpoint de salud para monitoreo (`/health`).
* Manejo de errores estructurado.
* Configuración basada en Docker y variables de entorno.
* Suite de pruebas de integración con Pytest.

## Setup y Ejecución

### Requisitos

* Docker y Docker Compose
* (Opcional) Python 3.11+ y `pip` para ejecución local
* Una API Key de [OpenRouter](https://openrouter.ai/)

---

### 1. Configuración del Entorno

1.  Clona este repositorio.
2.  Crea un archivo `.env` a partir del ejemplo:
    ```bash
    cp .env.example .env
    ```
3.  Edita el archivo `.env` y añade tu clave de OpenRouter:
    ```ini
    # OpenRouter API Configuration
    OPENROUTER_API_KEY=tu_api_key_aqui
    ```

---

### 2. Ejecución (Recomendado: Docker)

El proyecto está configurado para ejecutarse fácilmente con Docker Compose.

```bash
docker-compose up -d --build
```

La API estará disponible en `http://localhost:8000`.

Para detener el servicio:
```bash
docker-compose down
```

---

### 3. Ejecución (Alternativa: Local)

Si prefieres ejecutarlo localmente sin Docker:

1.  Crea un entorno virtual:
    ```bash
    python -m venv venv
    source venv/bin/activate  # (En Windows: venv\Scripts\activate)
    ```
2.  Instala las dependencias:
    ```bash
    pip install -r requirements.txt
    ```
3.  Ejecuta la aplicación:
    ```bash
    python -m src.main
    ```

## Ejecución de Pruebas

Este proyecto usa **Pytest** para las pruebas de integración. Las pruebas se ejecutan contra la aplicación en memoria y *simulan* (mock) las llamadas al LLM para resultados rápidos y predecibles.

1.  Asegúrate de tener las dependencias de desarrollo instaladas:
    ```bash
    pip install -r requirements.txt
    ```
2.  Ejecuta la suite de pruebas:
    ```bash
    pytest
    ```

## Contrato de la API

La documentación interactiva de Swagger está disponible en `http://localhost:8000/docs` cuando la API está en ejecución.

---

### Endpoint de Salud

Verifica el estado del servicio y la conexión con el LLM.

**`GET /health`**

* **Respuesta Exitosa (200 OK):**
    ```json
    {
      "status": "healthy",
      "timestamp": "2024-01-01T12:00:00Z",
      "llm_status": "operational",
      "llm_details": {
        "connected": true,
        "message": "Conexión exitosa con OpenRouter"
      }
    }
    ```

---

### Generar Plan de Estudio

Genera un nuevo plan de estudio basado en los parámetros proporcionados.

**`POST /generate-plan`**

* **Cuerpo de la Solicitud (Request):**
    ```json
    {
      "topics": ["Introducción a APIs", "REST", "Autenticación JWT"],
      "total_weeks": 4,
      "weekly_hours": 10,
      "start_date": "2024-02-01",
      "blocked_weeks": [],
      "milestones": []
    }
    ```

* **Respuesta Exitosa (200 OK):**
    ```json
    {
      "metadata": {
        "origin": "llm",
        "generation_date": "2024-01-15T10:30:00Z",
        "version": "1.0",
        "parameters_used": {
          "topics": ["Introducción a APIs", "REST", "Autenticación JWT"],
          "total_weeks": 4,
        }
      },
      "study_plan": {
        "summary": {
          "total_weeks": 4,
          "total_hours": 40.0,
          "topics_covered": 3,
          "topics_missed": 0,
          "review_sessions": 1,
          "assessment_sessions": 0
        },
        "weeks": [
          {
            "week_number": 1,
            "date_range": "2024-02-01 to 2024-02-07",
            "total_hours": 10,
            "topics": ["Introducción a APIs"],
            "objectives": ["Comprender fundamentos de APIs"],
            "activities": [
              {
                "type": "theory",
                "description": "Estudio de conceptos",
                "estimated_hours": 5,
                "resources": []
              }
            ],
            "milestones": []
          }
        ]
      },
      "topic_coverage": {
        "covered": ["Introducción a APIs", "REST", "Autenticación JWT"],
        "pending": [],
        "coverage_percentage": 100
      }
    }
    ```