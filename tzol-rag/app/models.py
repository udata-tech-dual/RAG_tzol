"""
Modelos SQLAlchemy para Tzol RAG.
Tablas: fragments, queries_log, tax_tables, depreciation_rates.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import Vector

from app.database import Base
from app.config import settings


class Fragment(Base):
    """
    Unidad mínima de conocimiento fiscal del RAG.
    Cada fila relevante del Excel maestro se convierte en un Fragment.
    """
    __tablename__ = "fragments"

    # Identificadores
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    fragment_id: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True,
        comment="Slug semántico único derivado del contenido"
    )

    # Contenido
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Embedding vectorial — dimensiones según EMBEDDING_DIMENSIONS en .env
    embedding: Mapped[list] = mapped_column(
        Vector(settings.embedding_dimensions),
        nullable=True,
        comment="Generado con OpenAI text-embedding-3-large"
    )

    # Origen en el Excel
    source_sheet: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    source_row: Mapped[int] = mapped_column(Integer, nullable=False)

    # Clasificación temática
    topic: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    subtopics: Mapped[dict] = mapped_column(JSONB, nullable=False, default=list)
    applicable_regimes: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=list,
        comment="Lista: RESICO | PFAE | Arrendamiento | Todos"
    )

    # Referencia legal y complejidad
    legal_reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    complexity_level: Mapped[str] = mapped_column(
        String(20), nullable=False, default="basico",
        comment="basico | intermedio | avanzado"
    )

    # Vigencia temporal
    effective_from: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)

    # Versionado
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    # Timestamps
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"<Fragment {self.fragment_id!r} topic={self.topic!r}>"


class QueryLog(Base):
    """
    Registro de cada consulta al RAG.
    Permite auditar uso, calidad y tiempos de respuesta.
    """
    __tablename__ = "queries_log"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    query_embedding: Mapped[list | None] = mapped_column(
        Vector(settings.embedding_dimensions), nullable=True
    )

    # Resultado del retrieval
    retrieved_fragments: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True,
        comment="Lista de fragment_ids recuperados con sus scores de similitud"
    )

    # Respuesta generada
    response_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    generation_model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Feedback y métricas
    user_feedback: Mapped[str | None] = mapped_column(
        String(20), nullable=True,
        comment="thumbs_up | thumbs_down | null"
    )
    response_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<QueryLog {str(self.id)[:8]} query={self.query_text[:40]!r}>"


class TaxTable(Base):
    """
    Tasas SAT, rangos ISR, tablas de subsidio al empleo.
    Datos puros — no van al RAG, se consultan directamente por cálculos.
    """
    __tablename__ = "tax_tables"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    period: Mapped[str] = mapped_column(String(20), nullable=False)
    table_type: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="ISR_MENSUAL | ISR_ANUAL | SUBSIDIO | IVA"
    )
    data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<TaxTable {self.table_type} {self.year}/{self.period}>"


class DepreciationRate(Base):
    """
    Porcentajes de depreciación por tipo de activo (LISR Art. 34 y 35).
    Datos puros — no van al RAG.
    """
    __tablename__ = "depreciation_rates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    asset_category: Mapped[str] = mapped_column(String(200), nullable=False)
    asset_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    annual_rate_pct: Mapped[int] = mapped_column(
        Integer, nullable=False,
        comment="Porcentaje anual de depreciación (ej: 25 = 25%)"
    )
    legal_reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<DepreciationRate {self.asset_category} {self.annual_rate_pct}%>"
