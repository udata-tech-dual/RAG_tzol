"""
Conexión asíncrona a PostgreSQL con SQLAlchemy 2.0 + asyncpg.
Incluye registro del tipo vector de pgvector.
"""

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from pgvector.sqlalchemy import Vector  # noqa: F401 — registra el tipo en SQLAlchemy

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class Base(DeclarativeBase):
    """Clase base para todos los modelos SQLAlchemy."""
    pass


# Motor asíncrono — un solo engine compartido por toda la app
engine = create_async_engine(
    settings.database_url,
    echo=False,           # True para ver SQL en desarrollo, False en producción
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,   # Verifica conexiones antes de usarlas
)

# Fábrica de sesiones asíncronas
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_session() -> AsyncSession:
    """
    Generador de sesiones para usar en inyección de dependencias.
    Garantiza que la sesión se cierre al terminar.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def create_tables() -> None:
    """Crea todas las tablas definidas en models.py si no existen."""
    from app import models  # noqa: F401 — necesario para que SQLAlchemy registre los modelos

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Tablas creadas o verificadas correctamente.")


async def dispose_engine() -> None:
    """Cierra todas las conexiones del pool. Usar al apagar la app."""
    await engine.dispose()
