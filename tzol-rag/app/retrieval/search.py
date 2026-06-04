"""
Módulo de búsqueda híbrida: convierte una QueryRequest en fragmentos relevantes.
Orquesta el embedding de la pregunta + la búsqueda vectorial filtrada en BD.
"""

from datetime import date

import app.database as _db
from app.embeddings.base import get_embedding_provider
from app.repositories.fragment_repository import FragmentRepository
from app.schemas.fragment import FragmentSearchResult
from app.schemas.query import QueryRequest
from app.retrieval.ranking import rerank
from app.logging_config import get_logger

logger = get_logger(__name__)

_DEFAULT_TOP_K = 10
_MIN_SIMILARITY = 0.30


class HybridSearcher:
    """
    Búsqueda híbrida: similitud coseno (pgvector) + filtros de régimen y vigencia.
    """

    def __init__(self, top_k: int = _DEFAULT_TOP_K, min_similarity: float = _MIN_SIMILARITY) -> None:
        self.top_k = top_k
        self.min_similarity = min_similarity
        self._embedding_provider = get_embedding_provider()

    async def search(self, request: QueryRequest) -> list[FragmentSearchResult]:
        """
        Ejecuta la búsqueda completa y devuelve fragmentos ordenados por relevancia.

        Args:
            request: QueryRequest con la pregunta y filtros opcionales.

        Returns:
            Lista de FragmentSearchResult ordenada por score descendente.
        """
        reference_date = _parse_date(request.reference_date)

        logger.info(
            "Búsqueda híbrida iniciada.",
            regime=request.regime,
            reference_date=str(reference_date),
        )

        # 1. Embed la pregunta
        query_embedding = await self._embedding_provider.embed_one(request.question)

        # 2. Búsqueda vectorial con filtros en BD
        async with _db.AsyncSessionLocal() as session:
            repo = FragmentRepository(session)
            raw_results = await repo.buscar_por_similitud(
                embedding=query_embedding,
                top_k=self.top_k * 2,  # traemos más para el re-ranking
                regime=request.regime,
                reference_date=reference_date,
            )

        # 3. Filtrar por score mínimo
        filtered = [(frag, score) for frag, score in raw_results if score >= self.min_similarity]

        if not filtered:
            logger.warning(
                "Búsqueda sin resultados sobre umbral mínimo.",
                umbral=self.min_similarity,
                total_crudos=len(raw_results),
            )

        # 4. Re-ranking y conversión a schema
        results = rerank(filtered, query=request.question, top_k=self.top_k)

        logger.info(
            "Búsqueda completada.",
            fragmentos_encontrados=len(results),
            top_score=results[0].similarity_score if results else 0.0,
        )
        return results


def _parse_date(date_str: str | None) -> date:
    """Convierte 'YYYY-MM-DD' a date. None → hoy."""
    if not date_str:
        return date.today()
    try:
        return date.fromisoformat(date_str)
    except ValueError:
        logger.warning("Fecha de referencia inválida, usando hoy.", valor=date_str)
        return date.today()
