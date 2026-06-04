"""
Chunker: convierte filas del Excel en fragmentos narrativos usando Claude Haiku.
Produce FragmentCreate listos para embebir y guardar en la BD.
"""

import asyncio
from datetime import date

from slugify import slugify

from app.ingestion.excel_reader import FilaExcel
from app.generation.base import get_generation_provider
from app.schemas.fragment import FragmentCreate
from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)

# Fecha de vigencia por defecto cuando el Excel no especifica
_EFFECTIVE_FROM_DEFAULT = date(2024, 1, 1)

# Regímenes válidos que Claude puede asignar
_REGIMENES_VALIDOS = {"RESICO", "PFAE", "Arrendamiento", "Todos"}


def _sanitizar_regimenes(regimenes: list) -> list[str]:
    """Filtra la lista de regímenes dejando solo los valores permitidos."""
    if not isinstance(regimenes, list):
        return ["Todos"]
    resultado = [r for r in regimenes if r in _REGIMENES_VALIDOS]
    return resultado if resultado else ["Todos"]


def _sanitizar_complexity(nivel: str | None) -> str:
    """Garantiza que el nivel de complejidad sea uno de los valores válidos."""
    if nivel in ("basico", "intermedio", "avanzado"):
        return nivel
    return "basico"


def _fragment_id_unico(base_id: str, sheet_name: str, row_number: int) -> str:
    """
    Genera un fragment_id único combinando el slug del chunker con la hoja y fila.
    Evita colisiones si Claude genera el mismo slug para dos filas distintas.
    """
    slug_base = slugify(base_id, separator="_", max_length=80)
    return f"{slug_base}_{sheet_name}_{row_number}"


class Chunker:
    """
    Orquesta la conversión de FilaExcel → FragmentCreate usando Claude Haiku.
    Maneja reintentos, validación de JSON y sanitización de metadatos.
    """

    def __init__(self) -> None:
        self._provider = get_generation_provider()
        self._effective_date_override = settings.effective_date_override

    def _effective_from(self) -> date:
        """Devuelve la fecha de vigencia: override de .env o default 2024-01-01."""
        if self._effective_date_override:
            try:
                return date.fromisoformat(self._effective_date_override)
            except ValueError:
                pass
        return _EFFECTIVE_FROM_DEFAULT

    async def chunk_fila(self, fila: FilaExcel) -> FragmentCreate | None:
        """
        Convierte una FilaExcel en un FragmentCreate.
        Devuelve None si la fila no tiene suficiente contenido para generar un fragmento.

        Args:
            fila: Fila del Excel ya leída y procesada.

        Returns:
            FragmentCreate listo para embebir, o None si la fila es inservible.
        """
        texto_fila = fila.to_text()
        if len(texto_fila.strip()) < 20:
            logger.warning(
                "Fila con muy poco contenido, se omite.",
                hoja=fila.sheet_name_raw,
                fila=fila.row_number,
            )
            return None

        try:
            chunk_dict = await self._provider.generate_chunk(
                row_data=texto_fila,
                sheet_name=fila.sheet_name_raw,
            )
        except Exception as e:
            logger.error(
                "Error al generar chunk con Claude.",
                hoja=fila.sheet_name_raw,
                fila=fila.row_number,
                error=str(e),
            )
            return None

        # Construir fragment_id único y seguro
        base_id = chunk_dict.get("fragment_id") or f"{fila.sheet_name}_row_{fila.row_number}"
        fragment_id = _fragment_id_unico(base_id, fila.sheet_name, fila.row_number)

        try:
            fragmento = FragmentCreate(
                fragment_id=fragment_id,
                title=str(chunk_dict.get("title", "Sin título"))[:500],
                content=chunk_dict.get("content", texto_fila),
                source_sheet=fila.sheet_name_raw,
                source_row=fila.row_number,
                topic=str(chunk_dict.get("topic", fila.sheet_name))[:100],
                subtopics=chunk_dict.get("subtopics", []),
                applicable_regimes=_sanitizar_regimenes(
                    chunk_dict.get("applicable_regimes", ["Todos"])
                ),
                legal_reference=chunk_dict.get("legal_reference"),
                complexity_level=_sanitizar_complexity(
                    chunk_dict.get("complexity_level")
                ),
                effective_from=self._effective_from(),
                effective_to=None,
                version=1,
            )
        except Exception as e:
            logger.error(
                "Error al construir FragmentCreate.",
                hoja=fila.sheet_name_raw,
                fila=fila.row_number,
                error=str(e),
            )
            return None

        logger.debug(
            "Fragmento generado.",
            fragment_id=fragment_id,
            hoja=fila.sheet_name_raw,
            palabras=len(fragmento.content.split()),
        )
        return fragmento

    async def chunk_filas(
        self,
        filas: list[FilaExcel],
        concurrencia: int = 3,
    ) -> list[FragmentCreate]:
        """
        Convierte una lista de filas en fragmentos con concurrencia controlada.
        Limita a 3 llamadas simultáneas a Claude para no saturar la API.

        Args:
            filas:       Lista de FilaExcel a procesar.
            concurrencia: Máximo de llamadas paralelas a Claude.

        Returns:
            Lista de FragmentCreate exitosos (omite los None).
        """
        semaforo = asyncio.Semaphore(concurrencia)

        async def chunk_con_limite(fila: FilaExcel) -> FragmentCreate | None:
            async with semaforo:
                return await self.chunk_fila(fila)

        tareas = [chunk_con_limite(f) for f in filas]
        resultados = await asyncio.gather(*tareas, return_exceptions=False)

        fragmentos = [r for r in resultados if r is not None]
        logger.info(
            "Chunking completado.",
            total_filas=len(filas),
            fragmentos_generados=len(fragmentos),
            omitidas=len(filas) - len(fragmentos),
        )
        return fragmentos
