"""
Configuración compartida de pytest para todos los tests del proyecto.

Problema: asyncpg mantiene conexiones en el pool del engine (singleton de módulo).
Cuando los tests usan event loops distintos, las conexiones del pool quedan
atadas al loop del primer test y los siguientes fallan.

Solución: reemplazar el engine por uno con NullPool en la sesión de tests.
NullPool cierra la conexión al terminar cada operación — sin reutilización
entre coroutines, sin conflictos de event loop.
"""

import pytest
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

import app.database as db_module
from app.config import settings


@pytest.fixture(scope="session", autouse=True)
def use_null_pool_engine():
    """Reemplaza el engine global por uno sin pool para la sesión de tests."""
    test_engine = create_async_engine(
        settings.database_url,
        poolclass=NullPool,
    )
    test_session_factory = async_sessionmaker(
        test_engine,
        expire_on_commit=False,
    )
    db_module.engine = test_engine
    db_module.AsyncSessionLocal = test_session_factory
    yield
    # NullPool no retiene conexiones; no hay cleanup pendiente.
