"""
Orquestador de la respuesta de Cora.
Une retrieval + generación + logging en una sola llamada.
"""

import time
from datetime import datetime, timezone

import app.database as _db
from app.retrieval.search import HybridSearcher
from app.generation.base import get_generation_provider
from app.embeddings.base import get_embedding_provider
from app.repositories.query_log_repository import QueryLogRepository
from app.schemas.query import QueryRequest, QueryResponse, QueryLogCreate
from app.logging_config import get_logger

logger = get_logger(__name__)


class Responder:
    """
    Orquesta el flujo completo: buscar fragmentos → generar respuesta → guardar log.
    """

    def __init__(self, top_k: int = 8) -> None:
        self._searcher = HybridSearcher(top_k=top_k)
        self._generator = get_generation_provider()
        self._embedding_provider = get_embedding_provider()

    async def responder(self, request: QueryRequest) -> QueryResponse:
        """
        Procesa una pregunta de usuario y devuelve la respuesta de Cora.

        Args:
            request: QueryRequest con pregunta y contexto del usuario.

        Returns:
            QueryResponse con la respuesta, fragmentos usados y metadata.
        """
        inicio = time.monotonic()

        # 1. Retrieval — buscar fragmentos relevantes
        fragmentos = await self._searcher.search(request)

        logger.info(
            "Retrieval completado.",
            fragmentos=len(fragmentos),
            top_score=fragmentos[0].similarity_score if fragmentos else 0,
        )

        # 2. Embedding de la pregunta para el log (reutilizamos el del searcher internamente)
        query_embedding = await self._embedding_provider.embed_one(request.question)

        # 3. Generación — Cora responde con base en los fragmentos
        respuesta_texto = await self._generator.generate_response(
            question=request.question,
            fragments=fragmentos,
            regime=request.regime,
            activity=request.activity,
        )

        elapsed_ms = int((time.monotonic() - inicio) * 1000)

        # 4. Guardar en queries_log
        log_data = QueryLogCreate(
            query_text=request.question,
            query_embedding=query_embedding,
            retrieved_fragments=[
                {"fragment_id": f.fragment_id, "score": f.similarity_score}
                for f in fragmentos
            ],
            response_text=respuesta_texto,
            generation_model=self._generator.model_name,
            embedding_model=self._embedding_provider.model_name,
            response_time_ms=elapsed_ms,
        )

        async with _db.AsyncSessionLocal() as session:
            repo = QueryLogRepository(session)
            log = await repo.create(log_data)
            await session.commit()
            query_id = log.id

        logger.info(
            "Respuesta de Cora entregada.",
            query_id=str(query_id),
            response_time_ms=elapsed_ms,
            fragmentos_usados=len(fragmentos),
        )

        return QueryResponse(
            query_id=query_id,
            question=request.question,
            answer=respuesta_texto,
            fragments_used=fragmentos,
            generation_model=self._generator.model_name,
            embedding_model=self._embedding_provider.model_name,
            response_time_ms=elapsed_ms,
            created_at=datetime.now(timezone.utc),
        )
