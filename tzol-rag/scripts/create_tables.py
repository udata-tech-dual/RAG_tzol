"""
Script de inicialización de tablas e índices en rag_db.
Uso: python scripts/create_tables.py
Requiere que .env esté configurado y que rag_db exista con pgvector habilitado.
"""

import asyncio
import sys
import os

# Asegurar que el path del proyecto esté disponible
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings
from app.logging_config import setup_logging, get_logger

setup_logging()
logger = get_logger("create_tables")


# SQL para índices especializados que SQLAlchemy no crea automáticamente
INDICES_SQL = [
    # HNSW sobre embedding en fragments — búsqueda vectorial aproximada rápida
    # m=16 y ef_construction=64 son buenos valores por defecto para colecciones medianas
    """
    CREATE INDEX IF NOT EXISTS idx_fragments_embedding_hnsw
    ON fragments
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);
    """,

    # HNSW sobre embedding en queries_log
    """
    CREATE INDEX IF NOT EXISTS idx_queries_log_embedding_hnsw
    ON queries_log
    USING hnsw (query_embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);
    """,

    # GIN sobre applicable_regimes para filtros por régimen en JSON
    """
    CREATE INDEX IF NOT EXISTS idx_fragments_regimes_gin
    ON fragments
    USING gin (applicable_regimes);
    """,

    # GIN sobre subtopics para búsquedas por subtema
    """
    CREATE INDEX IF NOT EXISTS idx_fragments_subtopics_gin
    ON fragments
    USING gin (subtopics);
    """,

    # BTree sobre complexity_level para filtros de complejidad
    """
    CREATE INDEX IF NOT EXISTS idx_fragments_complexity
    ON fragments (complexity_level);
    """,

    # Índice compuesto para filtros de vigencia temporal
    """
    CREATE INDEX IF NOT EXISTS idx_fragments_vigencia
    ON fragments (effective_from, effective_to);
    """,
]


async def crear_tablas() -> None:
    """Crea todas las tablas definidas en models.py usando SQLAlchemy."""
    from app.database import Base, engine
    import app.models  # noqa: F401 — registra los modelos en Base.metadata

    logger.info("Conectando a la base de datos...", db=settings.db_name, host=settings.db_host)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("Tablas creadas exitosamente.")


async def crear_indices() -> None:
    """Crea los índices especializados (HNSW, GIN) que SQLAlchemy no genera."""
    engine = create_async_engine(settings.database_url, echo=False)

    async with engine.begin() as conn:
        for i, sql in enumerate(INDICES_SQL, 1):
            nombre = sql.strip().split("\n")[1].strip().replace("CREATE INDEX IF NOT EXISTS ", "")
            await conn.execute(text(sql))
            logger.info(f"Índice {i}/{len(INDICES_SQL)} creado.", indice=nombre.split()[0])

    await engine.dispose()
    logger.info("Todos los índices creados exitosamente.")


async def validar() -> None:
    """Verifica que las tablas e índices existan en rag_db."""
    engine = create_async_engine(settings.database_url, echo=False)

    async with engine.connect() as conn:
        # Verificar tablas
        result = await conn.execute(text("""
            SELECT tablename
            FROM pg_tables
            WHERE schemaname = 'public'
            ORDER BY tablename;
        """))
        tablas = [row[0] for row in result.fetchall()]

        print("\n=== Tablas creadas ===")
        for tabla in tablas:
            print(f"  ✓ {tabla}")

        # Verificar índices
        result = await conn.execute(text("""
            SELECT indexname, tablename
            FROM pg_indexes
            WHERE schemaname = 'public'
            ORDER BY tablename, indexname;
        """))
        indices = result.fetchall()

        print("\n=== Índices creados ===")
        for idx_name, tabla in indices:
            print(f"  ✓ [{tabla}] {idx_name}")

        # Verificar dimensiones del vector
        result = await conn.execute(text("""
            SELECT column_name, udt_name
            FROM information_schema.columns
            WHERE table_name IN ('fragments', 'queries_log')
              AND column_name LIKE '%embedding%';
        """))
        print("\n=== Columnas vectoriales ===")
        for col, tipo in result.fetchall():
            print(f"  ✓ {col}: {tipo}")

    await engine.dispose()
    print("\n✓ Validación completada.\n")


async def main() -> None:
    print("=== Tzol RAG: Inicialización de base de datos ===\n")

    print("[1/3] Creando tablas...")
    await crear_tablas()

    print("[2/3] Creando índices especializados...")
    await crear_indices()

    print("[3/3] Validando estructura...")
    await validar()

    print("=== Base de datos lista para usarse ===")


if __name__ == "__main__":
    asyncio.run(main())
