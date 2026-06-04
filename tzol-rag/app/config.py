"""
Configuración centralizada de Tzol RAG.
Lee todas las variables desde .env usando pydantic-settings.
El resto del sistema importa solo desde aquí, nunca de os.environ directamente.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

# Raíz del proyecto: dos niveles arriba de este archivo (app/config.py → tzol-rag/)
_PROJECT_ROOT = Path(__file__).parent.parent
_ENV_FILE = _PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # --- Base de datos ---
    db_user: str = Field(default="tzol_ai")
    db_pass: str = Field(default="tzol_ai_pwd")
    db_host: str = Field(default="localhost")
    db_port: int = Field(default=5432)
    db_name: str = Field(default="tzol_ai_db")

    @property
    def database_url(self) -> str:
        """URL async para SQLAlchemy con asyncpg."""
        return (
            f"postgresql+asyncpg://{self.db_user}:{self.db_pass}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    # --- Embeddings ---
    openai_api_key: str = Field(default="")
    embedding_provider: str = Field(default="openai")
    embedding_model: str = Field(default="text-embedding-3-large")
    embedding_dimensions: int = Field(default=1536)

    # --- Generación (Cora y chunking) ---
    anthropic_api_key: str = Field(default="")
    generation_provider: str = Field(default="claude")
    chunker_model: str = Field(default="claude-haiku-4-5-20251001")
    generation_model: str = Field(default="claude-sonnet-4-6")

    # --- Comportamiento del RAG ---
    top_k_retrieval: int = Field(default=10)
    top_k_final: int = Field(default=5)
    effective_date_override: str = Field(default="")

    # --- Logging ---
    log_level: str = Field(default="INFO")
    log_file: str = Field(default="logs/rag.log")


# Instancia global — importar esto desde cualquier módulo
settings = Settings()
