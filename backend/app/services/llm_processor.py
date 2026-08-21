import json
import asyncio
import logging
import time
from google import genai
from google.genai import types
from app.config import get_settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Eres un asistente jurídico especializado en la creación de actas judiciales para la República del Ecuador.

Tu tarea es tomar una transcripción de audio de una diligencia judicial y generar un acta judicial estructurada en formato JSON.

El acta debe cumplir con el Código Orgánico de la Función Judicial (COFJ) de Ecuador.

El JSON de salida debe tener EXACTAMENTE esta estructura:

{
  "acta_judicial": {
    "marco_normativo": "Código Orgánico de la Función Judicial (COFJ) - República del Ecuador",
    "tipo_diligencia": "Tipo de diligencia identificada",
    "fecha_registro": "Fecha ISO 8601",
    "unidad_judicial": "Nombre de la unidad judicial si se menciona",
    "comparecientes": [
      {
        "nombre_identificado": "Nombre o descripción del compareciente",
        "identificacion_simulada": "Cédula simulada si disponible",
        "calidad_procesal": "Rol procesal (demandante, demandado, testigo, etc.)",
        "representacion": "Tipo de representación legal"
      }
    ],
    "desarrollo": {
      "resumen_tecnico_juridico": "Resumen formal del desarrollo de la diligencia",
      "observaciones_secretariales": "Observaciones adicionales"
    },
    "resoluciones_o_acuerdos": [
      {
        "codigo_resolucion": "RES-001",
        "descripcion": "Descripción de la resolución o acuerdo"
      }
    ]
  }
}

REGLAS:
1. Extrae todos los participantes mencionados en la transcripción
2. Identifica el tipo de diligencia (juicio, audiencia, declaración, etc.)
3. Redacta el resumen en lenguaje jurídico formal
4. Incluye todas las resoluciones o acuerdos mencionados
5. Si no hay información suficiente para un campo, usa "No especificado"
6. Responde SOLO con el JSON, sin texto adicional"""


MODEL_FALLBACK_ORDER = [
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-3.5-flash",
]

MAX_RETRIES_PER_MODEL = 1
RETRY_DELAY_SECONDS = 5


def _generate_acta_sync(
    user_prompt: str,
    model_name: str,
    api_key: str,
) -> dict:
    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=model_name,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.1,
        ),
    )

    raw_text = response.text.strip()

    if raw_text.startswith("```"):
        lines = raw_text.split("\n")
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        raw_text = "\n".join(lines)

    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError:
        result = {"acta_judicial": {"error": "No se pudo parsear la respuesta", "raw_response": raw_text}}

    return {
        "content": result,
        "raw_response": raw_text,
        "llm_model_used": model_name,
    }


def _try_generate(user_prompt: str, model_name: str, api_key: str) -> dict:
    last_error = None
    for attempt in range(MAX_RETRIES_PER_MODEL + 1):
        try:
            logger.info(f"[LLM] Intento {attempt + 1} con modelo {model_name}")
            result = _generate_acta_sync(user_prompt, model_name, api_key)
            logger.info(f"[LLM] Exito con modelo {model_name} en intento {attempt + 1}")
            return result
        except Exception as e:
            last_error = e
            error_type = type(e).__name__
            logger.warning(
                f"[LLM] Error con {model_name} (intento {attempt + 1}): "
                f"{error_type}: {str(e)}"
            )
            if attempt < MAX_RETRIES_PER_MODEL:
                logger.info(f"[LLM] Esperando {RETRY_DELAY_SECONDS}s antes de reintentar...")
                time.sleep(RETRY_DELAY_SECONDS)

    raise last_error


async def process_transcription_to_acta(
    transcription_text: str,
    meeting_info: dict = None,
    model_name: str = None,
) -> dict:
    settings = get_settings()

    user_prompt = f"Transcripción de la diligencia judicial:\n\n{transcription_text}"

    if meeting_info:
        context_parts = []
        if meeting_info.get("case_number"):
            context_parts.append(f"Número de caso: {meeting_info['case_number']}")
        if meeting_info.get("court_name"):
            context_parts.append(f"Unidad judicial: {meeting_info['court_name']}")
        if meeting_info.get("judge_name"):
            context_parts.append(f"Juez: {meeting_info['judge_name']}")
        if meeting_info.get("title"):
            context_parts.append(f"Asunto: {meeting_info['title']}")
        if context_parts:
            user_prompt = "Contexto de la diligencia:\n" + "\n".join(context_parts) + "\n\n" + user_prompt

    models_to_try = [model_name] if model_name else MODEL_FALLBACK_ORDER

    last_error = None
    for model in models_to_try:
        try:
            result = await asyncio.to_thread(_try_generate, user_prompt, model, settings.GOOGLE_API_KEY)
            return result
        except Exception as e:
            last_error = e
            logger.error(f"[LLM] Modelo {model} agotado, intentando siguiente...")
            continue

    raise Exception(
        f"Todos los modelos Gemini fallaron: {', '.join(models_to_try)}. "
        f"Ultimo error: {last_error}"
    )
