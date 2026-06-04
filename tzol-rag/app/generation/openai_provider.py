"""
Stub para proveedor de generación con OpenAI (GPT-4o).
No implementado aún — activar si se decide migrar o alternar con Claude.
Para activar: cambiar GENERATION_PROVIDER=openai en .env e implementar esta clase.
"""

from app.generation.base import GenerationProvider
from app.schemas.fragment import FragmentSearchResult


class OpenAIGenerationProvider(GenerationProvider):
    """Proveedor GPT-4o — pendiente de implementar."""

    @property
    def model_name(self) -> str:
        raise NotImplementedError("OpenAIGenerationProvider no está implementado aún.")

    @property
    def chunker_model_name(self) -> str:
        raise NotImplementedError("OpenAIGenerationProvider no está implementado aún.")

    async def generate_response(
        self,
        question: str,
        fragments: list[FragmentSearchResult],
        regime: str | None = None,
        activity: str | None = None,
        current_date: str | None = None,
    ) -> str:
        raise NotImplementedError(
            "OpenAIGenerationProvider no está implementado. "
            "Usa GENERATION_PROVIDER=claude en .env."
        )

    async def generate_chunk(self, row_data: str, sheet_name: str) -> dict:
        raise NotImplementedError(
            "OpenAIGenerationProvider no está implementado. "
            "Usa GENERATION_PROVIDER=claude en .env."
        )
