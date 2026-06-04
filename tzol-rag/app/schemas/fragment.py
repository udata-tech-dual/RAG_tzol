"""
Schemas Pydantic para fragmentos del RAG.
Son los contratos de datos entre módulos: ingesta, embeddings, retrieval y repositorio.
"""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class FragmentCreate(BaseModel):
    """
    Datos necesarios para crear un nuevo fragmento.
    Lo produce el chunker después de procesar una fila del Excel.
    """
    fragment_id: str = Field(description="Slug semántico único")
    title: str = Field(max_length=500)
    content: str = Field(min_length=50, description="Texto narrativo de 200-400 palabras")
    source_sheet: str = Field(max_length=100)
    source_row: int = Field(ge=1)
    topic: str = Field(max_length=100)
    subtopics: list[str] = Field(default_factory=list)
    applicable_regimes: list[str] = Field(
        default_factory=list,
        description="Valores permitidos: RESICO, PFAE, Arrendamiento, Todos"
    )
    legal_reference: Optional[str] = Field(default=None, max_length=500)
    complexity_level: str = Field(
        default="basico",
        pattern="^(basico|intermedio|avanzado)$"
    )
    effective_from: date = Field(description="Fecha desde la que aplica el fragmento")
    effective_to: Optional[date] = Field(default=None)
    version: int = Field(default=1, ge=1)


class FragmentWithEmbedding(FragmentCreate):
    """
    FragmentCreate con el embedding ya generado.
    Lo produce el módulo de embeddings antes de guardar en BD.
    """
    embedding: list[float] = Field(description="Vector generado con OpenAI")


class FragmentRead(BaseModel):
    """
    Fragmento completo leído desde la base de datos.
    Incluye id interno y timestamps de auditoría.
    """
    model_config = {"from_attributes": True}

    id: UUID
    fragment_id: str
    title: str
    content: str
    source_sheet: str
    source_row: int
    topic: str
    subtopics: list[str]
    applicable_regimes: list[str]
    legal_reference: Optional[str]
    complexity_level: str
    effective_from: date
    effective_to: Optional[date]
    version: int
    last_updated: datetime
    created_at: datetime
    updated_at: datetime


class FragmentSearchResult(BaseModel):
    """
    Fragmento recuperado en una búsqueda, con su score de similitud.
    Lo devuelve el módulo de retrieval al módulo de generación.
    """
    model_config = {"from_attributes": True}

    fragment_id: str
    title: str
    content: str
    topic: str
    applicable_regimes: list[str]
    legal_reference: Optional[str]
    complexity_level: str
    similarity_score: float = Field(ge=0.0, le=1.0)
