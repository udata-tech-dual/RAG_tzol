"""
Proveedor de generación con Claude (Anthropic).
Usa Haiku para chunking (económico, rápido) y Sonnet para respuestas de Cora (alta calidad).
"""

import json
from datetime import date

from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from anthropic import AsyncAnthropic, APIError, RateLimitError, APITimeoutError

from app.generation.base import GenerationProvider
from app.generation.prompts import (
    CORA_SYSTEM_PROMPT,
    CORA_USER_PROMPT,
    CHUNKER_SYSTEM_PROMPT,
    CHUNKER_USER_PROMPT,
    format_fragments_for_prompt,
)
from app.schemas.fragment import FragmentSearchResult
from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class ClaudeGenerationProvider(GenerationProvider):
    """
    Generación con Claude API (Anthropic).
    - Chunking: claude-haiku-4-5-20251001 (rápido y económico para procesar Excel)
    - Respuestas Cora: claude-sonnet-4-6 (calidad superior en fiscal mexicano)
    """

    def __init__(self) -> None:
        self._client = AsyncAnthropic(
            api_key=settings.anthropic_api_key,
            timeout=60.0,
        )
        self._generation_model = settings.generation_model
        self._chunker_model = settings.chunker_model

    @property
    def model_name(self) -> str:
        return self._generation_model

    @property
    def chunker_model_name(self) -> str:
        return self._chunker_model

    @retry(
        retry=retry_if_exception_type((RateLimitError, APITimeoutError, APIError)),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    async def generate_response(
        self,
        question: str,
        fragments: list[FragmentSearchResult],
        regime: str | None = None,
        activity: str | None = None,
        current_date: str | None = None,
    ) -> str:
        """
        Genera la respuesta de Cora usando los fragmentos del RAG como contexto.

        Args:
            question:     Pregunta del usuario.
            fragments:    Fragmentos relevantes recuperados.
            regime:       Régimen fiscal (RESICO, PFAE, Arrendamiento).
            activity:     Giro o actividad económica.
            current_date: Fecha de referencia fiscal.

        Returns:
            Texto de la respuesta de Cora.
        """
        fecha = current_date or date.today().isoformat()
        regimen = regime or "No especificado"
        actividad = activity or "No especificada"

        system_prompt = CORA_SYSTEM_PROMPT.format(current_date=fecha)
        user_prompt = CORA_USER_PROMPT.format(
            regime=regimen,
            activity=actividad,
            fragments_text=format_fragments_for_prompt(fragments),
            question=question,
        )

        response = await self._client.messages.create(
            model=self._generation_model,
            max_tokens=1024,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )

        respuesta = response.content[0].text
        logger.info(
            "Respuesta de Cora generada.",
            modelo=self._generation_model,
            tokens_entrada=response.usage.input_tokens,
            tokens_salida=response.usage.output_tokens,
            fragmentos_usados=len(fragments),
        )
        return respuesta

    @retry(
        retry=retry_if_exception_type((RateLimitError, APITimeoutError, APIError)),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    async def generate_chunk(self, row_data: str, sheet_name: str) -> dict:
        """
        Convierte una fila del Excel en un fragmento narrativo estructurado.
        Usa Haiku por velocidad y costo en la ingesta masiva.

        Args:
            row_data:   Datos de la fila como texto formateado.
            sheet_name: Nombre de la hoja Excel de origen.

        Returns:
            Diccionario con los campos del fragmento listos para FragmentCreate.

        Raises:
            ValueError: Si Claude devuelve JSON inválido o con campos faltantes.
        """
        user_prompt = CHUNKER_USER_PROMPT.format(
            sheet_name=sheet_name,
            row_data=row_data,
        )

        response = await self._client.messages.create(
            model=self._chunker_model,
            max_tokens=2048,
            system=CHUNKER_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        texto = response.content[0].text.strip()

        # Limpiar posibles bloques de código markdown que el modelo agregue
        if texto.startswith("```"):
            lineas = texto.split("\n")
            texto = "\n".join(lineas[1:-1])

        try:
            chunk = json.loads(texto)
        except json.JSONDecodeError as e:
            logger.error(
                "Claude devolvió JSON inválido en chunking.",
                hoja=sheet_name,
                error=str(e),
                respuesta_raw=texto[:200],
            )
            raise ValueError(f"JSON inválido del chunker: {e}") from e

        # Validar campos mínimos obligatorios
        campos_requeridos = {"fragment_id", "title", "content", "topic"}
        faltantes = campos_requeridos - set(chunk.keys())
        if faltantes:
            raise ValueError(f"El chunk generado no tiene los campos: {faltantes}")

        logger.debug(
            "Chunk generado.",
            hoja=sheet_name,
            fragment_id=chunk.get("fragment_id"),
            tokens=response.usage.input_tokens + response.usage.output_tokens,
        )
        return chunk
