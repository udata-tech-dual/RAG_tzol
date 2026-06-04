"""
Interfaz abstracta para proveedores de generación de texto.
El sistema solo depende de esta clase — cambiar de Claude a GPT es solo cambiar .env.
"""

from abc import ABC, abstractmethod

from app.schemas.fragment import FragmentSearchResult


class GenerationProvider(ABC):
    """
    Contrato que deben cumplir todos los proveedores de generación (LLMs).
    Recibe pregunta + contexto, devuelve respuesta de texto.
    """

    @abstractmethod
    async def generate_response(
        self,
        question: str,
        fragments: list[FragmentSearchResult],
        regime: str | None = None,
        activity: str | None = None,
        current_date: str | None = None,
    ) -> str:
        """
        Genera la respuesta de Cora dado el contexto del RAG.

        Args:
            question:     Pregunta original del usuario.
            fragments:    Fragmentos relevantes recuperados del RAG.
            regime:       Régimen fiscal del usuario (RESICO, PFAE, Arrendamiento).
            activity:     Giro o actividad económica del usuario.
            current_date: Fecha de referencia fiscal (YYYY-MM-DD).

        Returns:
            Texto de la respuesta generada por Cora.
        """
        ...

    @abstractmethod
    async def generate_chunk(self, row_data: str, sheet_name: str) -> dict:
        """
        Convierte una fila del Excel en un fragmento narrativo estructurado.
        Usado por el chunker durante la ingesta.

        Args:
            row_data:   Datos de la fila en formato texto.
            sheet_name: Nombre de la hoja Excel de origen.

        Returns:
            Diccionario con la estructura de FragmentCreate.
        """
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Nombre del modelo de generación para registrar en queries_log."""
        ...

    @property
    @abstractmethod
    def chunker_model_name(self) -> str:
        """Nombre del modelo usado para chunking (puede diferir del de generación)."""
        ...


def get_generation_provider() -> GenerationProvider:
    """
    Factory: devuelve el proveedor configurado en .env (GENERATION_PROVIDER).
    Importar esta función en lugar de instanciar proveedores directamente.
    """
    from app.config import settings

    provider = settings.generation_provider.lower()

    if provider == "claude":
        from app.generation.claude_provider import ClaudeGenerationProvider
        return ClaudeGenerationProvider()
    elif provider == "openai":
        from app.generation.openai_provider import OpenAIGenerationProvider
        return OpenAIGenerationProvider()
    else:
        raise ValueError(
            f"Proveedor de generación desconocido: '{provider}'. "
            "Valores válidos: claude, openai"
        )
