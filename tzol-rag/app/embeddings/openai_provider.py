"""
Proveedor de embeddings con OpenAI text-embedding-3-large.
Implementación activa — es el proveedor por defecto del sistema.
"""

from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from openai import AsyncOpenAI, APIError, RateLimitError, APITimeoutError

from app.embeddings.base import EmbeddingProvider
from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)

# Tamaño de lote para la ingesta — equilibrio entre costo y latencia
_BATCH_SIZE = 100


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """
    Genera embeddings usando OpenAI text-embedding-3-large.
    Soporta truncado de dimensiones vía parámetro 'dimensions' de la API.
    """

    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            timeout=30.0,
        )
        self._model = settings.embedding_model
        self._dimensions = settings.embedding_dimensions

    @property
    def dimensions(self) -> int:
        return self._dimensions

    @property
    def model_name(self) -> str:
        return self._model

    @retry(
        retry=retry_if_exception_type((RateLimitError, APITimeoutError, APIError)),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    async def embed_one(self, text: str) -> list[float]:
        """
        Embebe un solo texto. Usar para preguntas de usuarios en runtime.

        Args:
            text: Texto de la pregunta.

        Returns:
            Vector de floats con las dimensiones configuradas en .env.
        """
        text = text.strip().replace("\n", " ")

        response = await self._client.embeddings.create(
            model=self._model,
            input=text,
            dimensions=self._dimensions,
        )

        vector = response.data[0].embedding
        logger.debug("Embedding generado.", modelo=self._model, dimensiones=len(vector))
        return vector

    @retry(
        retry=retry_if_exception_type((RateLimitError, APITimeoutError, APIError)),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """
        Embebe una lista de textos en lotes de hasta 100.
        Usar durante la ingesta del Excel para optimizar costos.

        Args:
            texts: Lista de textos a embebir.

        Returns:
            Lista de vectores en el mismo orden que la entrada.
        """
        if not texts:
            return []

        textos_limpios = [t.strip().replace("\n", " ") for t in texts]
        todos_los_vectores: list[list[float]] = []

        # Procesar en lotes para no exceder límites de la API
        for i in range(0, len(textos_limpios), _BATCH_SIZE):
            lote = textos_limpios[i: i + _BATCH_SIZE]

            response = await self._client.embeddings.create(
                model=self._model,
                input=lote,
                dimensions=self._dimensions,
            )

            # La API devuelve los embeddings ordenados por índice
            vectores_lote = [item.embedding for item in sorted(response.data, key=lambda x: x.index)]
            todos_los_vectores.extend(vectores_lote)

            logger.info(
                "Lote de embeddings generado.",
                lote=f"{i // _BATCH_SIZE + 1}",
                textos_en_lote=len(lote),
                total_procesados=len(todos_los_vectores),
            )

        return todos_los_vectores
