"""
Schemas Pydantic para consultas y respuestas del RAG.
Contratos de entrada/salida del módulo de generación (Cora).
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.fragment import FragmentSearchResult


class QueryRequest(BaseModel):
    """
    Pregunta que llega al RAG desde la UI o la API.
    """
    question: str = Field(min_length=3, max_length=2000, description="Pregunta del usuario")
    regime: Optional[str] = Field(
        default=None,
        description="Régimen fiscal del usuario: RESICO | PFAE | Arrendamiento"
    )
    activity: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Giro o actividad económica del usuario"
    )
    # Permite filtrar por fecha de vigencia distinta a hoy (útil para pruebas)
    reference_date: Optional[str] = Field(
        default=None,
        description="Fecha de referencia YYYY-MM-DD. None = fecha actual del sistema"
    )


class QueryResponse(BaseModel):
    """
    Respuesta completa del RAG: texto de Cora + fragmentos usados + metadata.
    """
    query_id: UUID = Field(description="ID del registro en queries_log")
    question: str
    answer: str = Field(description="Respuesta generada por Cora")
    fragments_used: list[FragmentSearchResult] = Field(
        description="Fragmentos recuperados que sustentaron la respuesta"
    )
    generation_model: str
    embedding_model: str
    response_time_ms: int
    created_at: datetime


class QueryLogCreate(BaseModel):
    """
    Datos para registrar una consulta en queries_log.
    Lo usa el repositorio al guardar cada interacción.
    """
    query_text: str
    query_embedding: Optional[list[float]] = None
    retrieved_fragments: Optional[list[dict]] = None
    response_text: Optional[str] = None
    generation_model: Optional[str] = None
    embedding_model: Optional[str] = None
    response_time_ms: Optional[int] = None


class QueryFeedback(BaseModel):
    """
    Feedback del usuario sobre una respuesta de Cora.
    """
    query_id: UUID
    feedback: str = Field(pattern="^(thumbs_up|thumbs_down)$")
