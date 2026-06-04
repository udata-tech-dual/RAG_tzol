"""
Stub para proveedor de embeddings Anthropic.
No implementado aún — Anthropic no tiene embeddings propios en producción al momento.
Reservado para uso futuro si lanzan el servicio.
"""

from app.embeddings.base import EmbeddingProvider


class AnthropicEmbeddingProvider(EmbeddingProvider):
    """Proveedor Anthropic embeddings — pendiente de implementar."""

    @property
    def dimensions(self) -> int:
        raise NotImplementedError("AnthropicEmbeddingProvider no está implementado aún.")

    @property
    def model_name(self) -> str:
        raise NotImplementedError("AnthropicEmbeddingProvider no está implementado aún.")

    async def embed_one(self, text: str) -> list[float]:
        raise NotImplementedError(
            "AnthropicEmbeddingProvider no está implementado. "
            "Usa EMBEDDING_PROVIDER=openai en .env."
        )

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError(
            "AnthropicEmbeddingProvider no está implementado. "
            "Usa EMBEDDING_PROVIDER=openai en .env."
        )
