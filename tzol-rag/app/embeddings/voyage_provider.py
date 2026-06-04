"""
Stub para proveedor de embeddings Voyage AI.
No implementado aún — activar cuando se contrate el servicio.
Para activar: cambiar EMBEDDING_PROVIDER=voyage en .env e implementar esta clase.
"""

from app.embeddings.base import EmbeddingProvider


class VoyageEmbeddingProvider(EmbeddingProvider):
    """Proveedor Voyage AI — pendiente de implementar."""

    @property
    def dimensions(self) -> int:
        raise NotImplementedError("VoyageEmbeddingProvider no está implementado aún.")

    @property
    def model_name(self) -> str:
        raise NotImplementedError("VoyageEmbeddingProvider no está implementado aún.")

    async def embed_one(self, text: str) -> list[float]:
        raise NotImplementedError(
            "VoyageEmbeddingProvider no está implementado. "
            "Usa EMBEDDING_PROVIDER=openai en .env."
        )

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError(
            "VoyageEmbeddingProvider no está implementado. "
            "Usa EMBEDDING_PROVIDER=openai en .env."
        )
