"""
Repository de fragmentos: toda la lógica SQL de la tabla fragments vive aquí.
El pipeline y el retrieval usan este módulo — nunca escriben SQL directamente.
"""

from datetime import date

from sqlalchemy import select, delete, func, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Fragment
from app.schemas.fragment import FragmentCreate, FragmentWithEmbedding, FragmentRead
from app.logging_config import get_logger

logger = get_logger(__name__)


class FragmentRepository:
    """
    CRUD y búsquedas vectoriales sobre la tabla fragments.
    Todas las operaciones reciben una AsyncSession inyectada.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert(self, fragmento: FragmentWithEmbedding) -> Fragment:
        """
        Inserta o actualiza un fragmento.
        Si ya existe un fragment_id igual, actualiza el contenido y embedding.

        Args:
            fragmento: FragmentWithEmbedding con todos los datos y el vector.

        Returns:
            El modelo Fragment guardado en la BD.
        """
        stmt = (
            pg_insert(Fragment)
            .values(
                fragment_id=fragmento.fragment_id,
                title=fragmento.title,
                content=fragmento.content,
                embedding=fragmento.embedding,
                source_sheet=fragmento.source_sheet,
                source_row=fragmento.source_row,
                topic=fragmento.topic,
                subtopics=fragmento.subtopics,
                applicable_regimes=fragmento.applicable_regimes,
                legal_reference=fragmento.legal_reference,
                complexity_level=fragmento.complexity_level,
                effective_from=fragmento.effective_from,
                effective_to=fragmento.effective_to,
                version=fragmento.version,
            )
            .on_conflict_do_update(
                index_elements=["fragment_id"],
                set_={
                    "title": fragmento.title,
                    "content": fragmento.content,
                    "embedding": fragmento.embedding,
                    "topic": fragmento.topic,
                    "subtopics": fragmento.subtopics,
                    "applicable_regimes": fragmento.applicable_regimes,
                    "legal_reference": fragmento.legal_reference,
                    "complexity_level": fragmento.complexity_level,
                    "effective_from": fragmento.effective_from,
                    "effective_to": fragmento.effective_to,
                    "version": fragmento.version,
                    "last_updated": func.now(),
                    "updated_at": func.now(),
                },
            )
            .returning(Fragment)
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.scalar_one()

    async def bulk_upsert(self, fragmentos: list[FragmentWithEmbedding]) -> int:
        """
        Inserta o actualiza una lista de fragmentos en una sola transacción.

        Args:
            fragmentos: Lista de FragmentWithEmbedding.

        Returns:
            Número de fragmentos procesados.
        """
        if not fragmentos:
            return 0

        for frag in fragmentos:
            await self.upsert(frag)

        logger.info("Bulk upsert completado.", total=len(fragmentos))
        return len(fragmentos)

    async def get_by_fragment_id(self, fragment_id: str) -> Fragment | None:
        """Busca un fragmento por su slug semántico."""
        result = await self._session.execute(
            select(Fragment).where(Fragment.fragment_id == fragment_id)
        )
        return result.scalar_one_or_none()

    async def buscar_por_similitud(
        self,
        embedding: list[float],
        top_k: int = 10,
        regime: str | None = None,
        reference_date: date | None = None,
    ) -> list[tuple[Fragment, float]]:
        """
        Búsqueda híbrida: similitud coseno vectorial + filtros por régimen y vigencia.

        Args:
            embedding:      Vector de la pregunta del usuario.
            top_k:          Número de resultados a devolver.
            regime:         Filtrar por régimen fiscal (RESICO, PFAE, Arrendamiento).
            reference_date: Filtrar fragmentos vigentes en esta fecha (None = hoy).

        Returns:
            Lista de tuplas (Fragment, score) ordenada por similitud descendente.
        """
        fecha = reference_date or date.today()

        # Construir condiciones de filtro opcionales
        filtros = [
            # Solo fragmentos con embedding generado
            Fragment.embedding.is_not(None),
            # Vigencia: effective_from <= fecha
            Fragment.effective_from <= fecha,
            # Vigencia: effective_to es null (aún vigente) o >= fecha
            (Fragment.effective_to.is_(None)) | (Fragment.effective_to >= fecha),
        ]

        if regime and regime != "Todos":
            # Busca el régimen en el array JSONB (incluye si contiene "Todos")
            # Nota: cast() en lugar de :: evita ambigüedad en el parser de text()
            filtros.append(
                text(
                    "applicable_regimes @> cast(:regime_val as jsonb)"
                    " OR applicable_regimes @> cast('\"Todos\"' as jsonb)"
                ).bindparams(regime_val=f'"{regime}"')
            )

        stmt = (
            select(
                Fragment,
                Fragment.embedding.cosine_distance(embedding).label("distancia"),
            )
            .where(*filtros)
            .order_by("distancia")
            .limit(top_k)
        )

        result = await self._session.execute(stmt)
        filas = result.all()

        # Convertir distancia coseno a score de similitud (1 - distancia)
        return [(frag, round(1.0 - float(dist), 4)) for frag, dist in filas]

    async def contar_por_hoja(self) -> dict[str, int]:
        """Devuelve cuántos fragmentos hay por hoja del Excel."""
        result = await self._session.execute(
            select(Fragment.source_sheet, func.count().label("total"))
            .group_by(Fragment.source_sheet)
            .order_by(Fragment.source_sheet)
        )
        return {row.source_sheet: row.total for row in result.all()}

    async def total(self) -> int:
        """Cuenta el total de fragmentos en la BD."""
        result = await self._session.execute(select(func.count()).select_from(Fragment))
        return result.scalar_one()

    async def eliminar_por_hoja(self, source_sheet: str) -> int:
        """
        Elimina todos los fragmentos de una hoja específica.
        Útil para re-ingestar una sola hoja sin afectar las demás.

        Returns:
            Número de fragmentos eliminados.
        """
        result = await self._session.execute(
            delete(Fragment).where(Fragment.source_sheet == source_sheet)
        )
        await self._session.flush()
        eliminados = result.rowcount
        logger.info("Fragmentos eliminados.", hoja=source_sheet, total=eliminados)
        return eliminados
