"""
Interfaz abstracta para proveedores de embeddings.
El resto del sistema solo depende de esta clase — nunca de la implementación concreta.
Para cambiar de OpenAI a Voyage o cualquier otro: solo cambiar EMBEDDING_PROVIDER en .env.
"""

from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """
    Contrato que deben cumplir todos los proveedores de embeddings.
    Recibe texto, devuelve vector de floats.
    """

    @abstractmethod
    async def embed_one(self, text: str) -> list[float]:
        """
        Genera el embedding de un solo texto.
        Usar para embebir preguntas de usuarios en tiempo real.

        Args:
            text: Texto a embebir (pregunta del usuario o fragmento individual).

        Returns:
            Lista de floats con el vector de embedding.
        """
        ...

    @abstractmethod
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """
        Genera embeddings para una lista de textos en lote.
        Usar durante la ingesta del Excel para optimizar costos y latencia.

        Args:
            texts: Lista de textos a embebir (máx. 100 por lote recomendado).

        Returns:
            Lista de vectores, uno por cada texto, en el mismo orden.
        """
        ...

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """Número de dimensiones del vector que genera este proveedor."""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Nombre del modelo de embeddings para registrar en logs y queries_log."""
        ...


def get_embedding_provider() -> EmbeddingProvider:
    """
    Factory: devuelve el proveedor configurado en .env (EMBEDDING_PROVIDER).
    Importar esta función en lugar de instanciar proveedores directamente.
    """
    from app.config import settings

    provider = settings.embedding_provider.lower()

    if provider == "openai":
        from app.embeddings.openai_provider import OpenAIEmbeddingProvider
        return OpenAIEmbeddingProvider()
    elif provider == "voyage":
        from app.embeddings.voyage_provider import VoyageEmbeddingProvider
        return VoyageEmbeddingProvider()
    elif provider == "anthropic":
        from app.embeddings.anthropic_provider import AnthropicEmbeddingProvider
        return AnthropicEmbeddingProvider()
    else:
        raise ValueError(
            f"Proveedor de embeddings desconocido: '{provider}'. "
            "Valores válidos: openai, voyage, anthropic"
        )
