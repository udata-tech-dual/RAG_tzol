"""
Repository para queries_log: guarda cada consulta y permite actualizar el feedback.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import QueryLog
from app.schemas.query import QueryLogCreate
from app.logging_config import get_logger

logger = get_logger(__name__)


class QueryLogRepository:

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, data: QueryLogCreate) -> QueryLog:
        """Guarda una nueva entrada en queries_log y devuelve el registro creado."""
        log = QueryLog(
            query_text=data.query_text,
            query_embedding=data.query_embedding,
            retrieved_fragments=data.retrieved_fragments,
            response_text=data.response_text,
            generation_model=data.generation_model,
            embedding_model=data.embedding_model,
            response_time_ms=data.response_time_ms,
        )
        self._session.add(log)
        await self._session.flush()
        logger.debug("Query log creado.", query_id=str(log.id))
        return log

    async def update_feedback(self, query_id: uuid.UUID, feedback: str) -> bool:
        """
        Actualiza el feedback (thumbs_up / thumbs_down) de una consulta.

        Returns:
            True si el registro existía y se actualizó, False si no se encontró.
        """
        result = await self._session.execute(
            select(QueryLog).where(QueryLog.id == query_id)
        )
        log = result.scalar_one_or_none()
        if not log:
            return False
        log.user_feedback = feedback
        await self._session.flush()
        logger.info("Feedback actualizado.", query_id=str(query_id), feedback=feedback)
        return True
