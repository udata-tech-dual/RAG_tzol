"""
Configuración de logging estructurado con structlog.
Escribe a consola y a archivo de log simultáneamente.
"""

import logging
import logging.handlers
import os
import structlog

from app.config import settings


def setup_logging() -> None:
    """
    Inicializa structlog con salida a consola (legible) y archivo (JSON).
    Llamar una sola vez al arrancar la aplicación.
    """
    os.makedirs(os.path.dirname(settings.log_file), exist_ok=True)

    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    # Handler de archivo con rotación (10 MB, 5 backups)
    file_handler = logging.handlers.RotatingFileHandler(
        settings.log_file,
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )

    # Handler de consola
    console_handler = logging.StreamHandler()

    logging.basicConfig(
        level=log_level,
        handlers=[file_handler, console_handler],
        format="%(message)s",
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer(),  # Legible en consola
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """Devuelve un logger nombrado para el módulo dado."""
    return structlog.get_logger(name)
