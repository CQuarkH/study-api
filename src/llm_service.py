"""
Servicio de integración con LLM para generación de planes de estudio
"""
import os
import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import asyncio
import importlib


class LLMService:
    """Servicio para interactuar con OpenRouter y generar planes de estudio"""

    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.app_url = os.getenv("APP_URL", "http://localhost:8000")
        self.app_name = os.getenv("APP_NAME", "Study Plan Generator")
        self.base_url = "https://openrouter.ai/api/v1"
        self.model = ""  # Modelo de Deepseek
        self._client = None

    async def _get_client(self):
        """Obtiene el cliente OpenAI configurado dinámicamente"""
        if self._client is None:
            openai_module = importlib.import_module("openai")
            AsyncOpenAI = getattr(openai_module, "AsyncOpenAI")

            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
                default_headers={
                    "HTTP-Referer": self.app_url,
                    "X-Title": self.app_name,
                }
            )
        return self._client

    def _build_system_prompt(self) -> str:
        """Construye el prompt del sistema para la generación de planes"""
        return """Eres un experto diseñador de planes de estudio. Tu tarea es crear planes estructurados, realistas y pedagógicamente sólidos.

INSTRUCCIONES:
1. Analiza los temas proporcionados y organízalos de manera lógica y progresiva
2. Distribuye el contenido uniformemente considerando las horas semanales disponibles
3. Incluye diferentes tipos de actividades: teoría, práctica, revisión, evaluación
4. Respeta las semanas bloqueadas y los hitos proporcionados
5. Asegúrate de que TODOS los temas solicitados estén cubiertos

FORMATO DE RESPUESTA:
Debes responder ÚNICAMENTE con un JSON válido con la siguiente estructura:

{
  "summary": {
    "total_weeks": int,
    "total_hours": float,
    "topics_covered": int,
    "topics_missed": int,
    "review_sessions": int,
    "assessment_sessions": int
  },
  "weeks": [
    {
      "week_number": int,
      "date_range": "YYYY-MM-DD to YYYY-MM-DD",
      "total_hours": float,
      "topics": ["topic1", "topic2"],
      "objectives": ["objetivo1", "objetivo2"],
      "activities": [
        {
          "type": "theory|practice|review|assessment",
          "description": "descripción detallada",
          "estimated_hours": float,
          "resources": ["recurso1", "recurso2"]
        }
      ],
      "milestones": []
    }
  ],
  "topic_coverage": {
    "covered": ["tema1", "tema2"],
    "pending": [],
    "coverage_percentage": 100.0
  }
}

REGLAS IMPORTANTES:
- No incluyas explicaciones adicionales, solo el JSON
- Asegúrate de que la suma de horas por actividad no exceda las horas semanales disponibles
- Cada semana debe tener al menos una actividad
- Los tipos de actividad válidos son: "theory", "practice", "review", "assessment"
- La cobertura debe ser del 100% (todos los temas en "covered", ninguno en "pending")
"""

    def _build_user_prompt(self, topics: List[str], total_weeks: int, weekly_hours: float,
                           start_date: str, blocked_weeks: List[int], milestones: List[str]) -> str:
        """Construye el prompt del usuario con los parámetros específicos"""

        start_datetime = datetime.strptime(start_date, '%Y-%m-%d')

        blocked_info = ""
        if blocked_weeks:
            blocked_info = f"\nSemanas bloqueadas (no incluir contenido): {
                ', '.join(map(str, blocked_weeks))}"

        milestones_info = ""
        if milestones:
            milestones_info = f"\nHitos importantes a incluir: {
                ', '.join(milestones)}"

        prompt = f"""
PARÁMETROS DEL PLAN DE ESTUDIO:

Temas a cubrir: {', '.join(topics)}
Duración total: {total_weeks} semanas
Horas semanales disponibles: {weekly_hours} horas
Fecha de inicio: {start_date}{blocked_info}{milestones_info}

Número total de temas: {len(topics)}

INSTRUCCIONES ESPECÍFICAS:
- Distribuir los {len(topics)} temas a lo largo de {total_weeks} semanas
- Cada semana no debe exceder {weekly_hours} horas de actividades
- Incluir sesiones de revisión y evaluación periódicas
- Progresión lógica de conceptos básicos a avanzados
- Balancear teoría y práctica en cada tema

Genera el plan de estudio en formato JSON siguiendo exactamente la estructura especificada.
"""
        return prompt.strip()

    async def generate_study_plan(self, topics: List[str], total_weeks: int,
                                  weekly_hours: float, start_date: str,
                                  blocked_weeks: Optional[List[int]] = None,
                                  milestones: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Genera un plan de estudio usando el LLM

        Args:
            topics: Lista de temas a cubrir
            total_weeks: Número total de semanas
            weekly_hours: Horas semanales disponibles
            start_date: Fecha de inicio en formato YYYY-MM-DD
            blocked_weeks: Semanas bloqueadas (opcional)
            milestones: Hitos importantes (opcional)

        Returns:
            Dict con el plan de estudio estructurado

        Raises:
            Exception: Si hay error en la generación o el JSON no es válido
        """
        if not self.api_key:
            raise Exception("API key de OpenRouter no configurada")

        if blocked_weeks is None:
            blocked_weeks = []
        if milestones is None:
            milestones = []

        try:
            client = await self._get_client()

            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(
                topics, total_weeks, weekly_hours, start_date, blocked_weeks, milestones
            )

            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=4000,
                timeout=30.0
            )

            content = response.choices[0].message.content.strip()

            try:
                parsed_response = json.loads(content)
            except json.JSONDecodeError as json_err:
                raise Exception(
                    f"Respuesta del LLM no es JSON válido: {str(json_err)}")

            validated_plan = self._validate_and_enhance_response(
                parsed_response, topics, total_weeks, weekly_hours, start_date
            )

            return validated_plan

        except Exception as e:
            raise Exception(f"Error al generar plan de estudio: {str(e)}")

    def _validate_and_enhance_response(self, response: Dict[str, Any],
                                       original_topics: List[str], total_weeks: int,
                                       weekly_hours: float, start_date: str) -> Dict[str, Any]:
        """
        Valida y mejora la respuesta del LLM

        Args:
            response: Respuesta parseada del LLM
            original_topics: Temas originalmente solicitados
            total_weeks: Número de semanas original
            weekly_hours: Horas semanales originales
            start_date: Fecha de inicio original

        Returns:
            Respuesta validada y mejorada
        """

        required_keys = ['summary', 'weeks', 'topic_coverage']
        for key in required_keys:
            if key not in response:
                raise Exception(
                    f"Respuesta del LLM inválida: falta clave '{key}'")

        covered_topics = set(response['topic_coverage'].get('covered', []))
        pending_topics = set(response['topic_coverage'].get('pending', []))
        original_topics_set = set(original_topics)

        missing_topics = original_topics_set - covered_topics
        extra_topics = covered_topics - original_topics_set

        if missing_topics:
            pending_topics.update(missing_topics)
            response['topic_coverage']['pending'] = list(pending_topics)
            response['topic_coverage']['covered'] = list(
                covered_topics - missing_topics)

        # Recalcular porcentaje de cobertura
        total_topics = len(original_topics)
        covered_count = len(response['topic_coverage']['covered'])
        response['topic_coverage']['coverage_percentage'] = (
            covered_count / total_topics) * 100

        # Actualizar summary
        response['summary']['topics_covered'] = covered_count
        response['summary']['topics_missed'] = total_topics - covered_count

        # Validar fechas en semanas
        start_datetime = datetime.strptime(start_date, '%Y-%m-%d')
        for i, week in enumerate(response['weeks']):
            week_start = start_datetime + timedelta(weeks=i)
            week_end = week_start + timedelta(days=6)
            week['date_range'] = f"{week_start.strftime(
                '%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}"

            # Validar que no exceda las horas semanales
            total_activity_hours = sum(activity.get(
                'estimated_hours', 0) for activity in week.get('activities', []))
            if total_activity_hours > weekly_hours:
                scale_factor = weekly_hours / total_activity_hours
                for activity in week['activities']:
                    activity['estimated_hours'] = round(
                        activity['estimated_hours'] * scale_factor, 1)
                week['total_hours'] = weekly_hours
            else:
                week['total_hours'] = total_activity_hours

        return response

    async def test_connection(self) -> Dict[str, Any]:
        """
        Prueba la conexión con el LLM

        Returns:
            Dict con el resultado de la prueba
        """
        try:
            client = await self._get_client()

            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": "Responde solo 'OK' si puedes procesar este mensaje."}],
                max_tokens=10,
                timeout=10.0
            )

            content = response.choices[0].message.content.strip()

            return {
                "status": "success",
                "message": "Conexión exitosa con OpenRouter",
                "response": content,
                "model": self.model
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Error al conectar con OpenRouter: {str(e)}",
                "response": None,
                "model": self.model
            }


llm_service = LLMService()


async def generate_study_plan_with_llm(topics: List[str], total_weeks: int,
                                       weekly_hours: float, start_date: str,
                                       blocked_weeks: Optional[List[int]] = None,
                                       milestones: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Función de conveniencia para generar planes de estudio

    Args:
        topics: Lista de temas a cubrir
        total_weeks: Número total de semanas
        weekly_hours: Horas semanales disponibles
        start_date: Fecha de inicio en formato YYYY-MM-DD
        blocked_weeks: Semanas bloqueadas (opcional)
        milestones: Hitos importantes (opcional)

    Returns:
        Dict con el plan de estudio estructurado
    """
    return await llm_service.generate_study_plan(
        topics, total_weeks, weekly_hours, start_date, blocked_weeks, milestones
    )


async def test_llm_connection() -> Dict[str, Any]:
    """
    Función de conveniencia para probar la conexión con el LLM

    Returns:
        Dict con el resultado de la prueba
    """
    return await llm_service.test_connection()
