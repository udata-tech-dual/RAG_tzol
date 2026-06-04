"""
Pipeline de ingesta: orquesta leer Excel → chunk → embed → guardar en BD.
Es el punto de entrada para todo el proceso de ingesta.
"""

import asyncio
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.ingestion.excel_reader import ExcelReader, HOJAS_RAG
from app.ingestion.chunker import Chunker
from app.embeddings.base import get_embedding_provider
from app.schemas.fragment import FragmentWithEmbedding
from app.repositories.fragment_repository import FragmentRepository
from app.database import AsyncSessionLocal
from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)

# Tamaño del lote para embeddings: 100 fragmentos por llamada a OpenAI
_EMBED_BATCH_SIZE = 100


async def _embebir_fragmentos(fragmentos, embedding_provider) -> list[FragmentWithEmbedding]:
    """
    Genera embeddings para una lista de FragmentCreate en lotes de 100.
    Combina el contenido del título + cuerpo para un embedding más rico.
    """
    textos = [f"{frag.title}. {frag.content}" for frag in fragmentos]
    todos_los_vectores: list[list[float]] = []

    for i in range(0, len(textos), _EMBED_BATCH_SIZE):
        lote = textos[i: i + _EMBED_BATCH_SIZE]
        vectores = await embedding_provider.embed_batch(lote)
        todos_los_vectores.extend(vectores)
        logger.info(
            "Lote de embeddings generado.",
            procesados=min(i + _EMBED_BATCH_SIZE, len(textos)),
            total=len(textos),
        )

    return [
        FragmentWithEmbedding(**frag.model_dump(), embedding=vector)
        for frag, vector in zip(fragmentos, todos_los_vectores)
    ]


async def ingestar_hoja(
    excel_path: str | Path,
    sheet_name_raw: str,
    limpiar_antes: bool = False,
) -> dict:
    """
    Ingesta completa de una sola hoja del Excel.
    Útil para actualizaciones parciales sin re-procesar todo.

    Args:
        excel_path:      Ruta al archivo Excel maestro.
        sheet_name_raw:  Nombre exacto de la hoja (ej: '14. Glosario').
        limpiar_antes:   Si True, elimina los fragmentos existentes de esa hoja antes de ingestar.

    Returns:
        Diccionario con estadísticas de la ingesta.
    """
    logger.info("Iniciando ingesta de hoja.", hoja=sheet_name_raw)

    # 1. Leer filas del Excel
    with ExcelReader(excel_path) as reader:
        filas = list(reader.leer_hoja_rag(sheet_name_raw))

    if not filas:
        logger.warning("La hoja no tiene filas de datos.", hoja=sheet_name_raw)
        return {"hoja": sheet_name_raw, "filas": 0, "fragmentos": 0, "guardados": 0}

    logger.info("Filas leídas del Excel.", hoja=sheet_name_raw, filas=len(filas))

    # 2. Chunking con Claude Haiku
    chunker = Chunker()
    fragmentos = await chunker.chunk_filas(filas, concurrencia=3)

    if not fragmentos:
        logger.warning("Chunking no produjo fragmentos.", hoja=sheet_name_raw)
        return {"hoja": sheet_name_raw, "filas": len(filas), "fragmentos": 0, "guardados": 0}

    # 3. Embeddings con OpenAI
    embedding_provider = get_embedding_provider()
    fragmentos_con_embedding = await _embebir_fragmentos(fragmentos, embedding_provider)

    # 4. Guardar en BD
    async with AsyncSessionLocal() as session:
        repo = FragmentRepository(session)

        if limpiar_antes:
            eliminados = await repo.eliminar_por_hoja(sheet_name_raw)
            logger.info("Fragmentos anteriores eliminados.", hoja=sheet_name_raw, eliminados=eliminados)

        guardados = await repo.bulk_upsert(fragmentos_con_embedding)
        await session.commit()

    resultado = {
        "hoja": sheet_name_raw,
        "filas_leidas": len(filas),
        "fragmentos_generados": len(fragmentos),
        "fragmentos_guardados": guardados,
        "embedding_model": embedding_provider.model_name,
        "embedding_dimensions": embedding_provider.dimensions,
    }
    logger.info("Ingesta de hoja completada.", **resultado)
    return resultado


async def ingestar_todo(
    excel_path: str | Path,
    limpiar_antes: bool = False,
    solo_hojas: list[str] | None = None,
) -> dict:
    """
    Ingesta completa de todas las hojas RAG del Excel (o las especificadas).

    Args:
        excel_path:    Ruta al Excel maestro.
        limpiar_antes: Si True, re-ingesta desde cero (borra fragmentos existentes).
        solo_hojas:    Lista de nombres de hojas a procesar (None = todas).

    Returns:
        Diccionario con resultados por hoja y totales.
    """
    with ExcelReader(excel_path) as reader:
        hojas_disponibles = reader.hojas_disponibles()

    hojas_a_procesar = hojas_disponibles["rag"]
    if solo_hojas:
        hojas_a_procesar = [h for h in hojas_a_procesar if h in solo_hojas]

    logger.info(
        "Iniciando ingesta completa.",
        hojas=len(hojas_a_procesar),
        limpiar_antes=limpiar_antes,
    )

    resultados = []
    totales = {"filas_leidas": 0, "fragmentos_generados": 0, "fragmentos_guardados": 0}

    for hoja in hojas_a_procesar:
        try:
            resultado = await ingestar_hoja(excel_path, hoja, limpiar_antes=limpiar_antes)
            resultados.append(resultado)
            totales["filas_leidas"] += resultado.get("filas_leidas", 0)
            totales["fragmentos_generados"] += resultado.get("fragmentos_generados", 0)
            totales["fragmentos_guardados"] += resultado.get("fragmentos_guardados", 0)
        except Exception as e:
            logger.error("Error al ingestar hoja.", hoja=hoja, error=str(e))
            resultados.append({"hoja": hoja, "error": str(e)})

    logger.info("Ingesta completa finalizada.", **totales)
    return {"hojas": resultados, "totales": totales}
