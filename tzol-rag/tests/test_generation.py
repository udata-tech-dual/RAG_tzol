"""
Tests del proveedor de generación Claude.
Valida: chunking con Haiku, respuesta de Cora con Sonnet.
"""

import pytest

from app.generation.base import get_generation_provider
from app.generation.claude_provider import ClaudeGenerationProvider
from app.schemas.fragment import FragmentSearchResult
from app.config import settings


@pytest.fixture
def provider() -> ClaudeGenerationProvider:
    return get_generation_provider()


@pytest.fixture
def fragmento_ejemplo() -> FragmentSearchResult:
    return FragmentSearchResult(
        fragment_id="resico_limite_ingresos",
        title="Límite de ingresos anuales en RESICO",
        content=(
            "El Régimen Simplificado de Confianza (RESICO) está diseñado para personas físicas "
            "con ingresos anuales de hasta 3.5 millones de pesos. Este límite incluye todos los "
            "ingresos del contribuyente, sin importar la actividad que los genere. Si en algún "
            "momento del año se supera este monto, el contribuyente debe cambiar al régimen de "
            "actividades empresariales y profesionales (PFAE) a partir del mes siguiente."
        ),
        topic="regimen_fiscal",
        applicable_regimes=["RESICO"],
        legal_reference="LISR Art. 113-E",
        complexity_level="basico",
        similarity_score=0.92,
    )


@pytest.mark.asyncio
async def test_generate_chunk_devuelve_dict(provider):
    """El chunker convierte datos de una fila en un diccionario estructurado."""
    row_data = """
    Concepto: RESICO - Régimen Simplificado de Confianza
    Descripción: Régimen fiscal para personas físicas con ingresos hasta 3.5 millones anuales
    Tasa ISR: 1% al 2.5% según nivel de ingresos
    Regímenes aplicables: RESICO
    Fundamento legal: LISR Art. 113-E
    """

    chunk = await provider.generate_chunk(row_data=row_data, sheet_name="Regímenes")

    assert isinstance(chunk, dict), "El chunk debe ser un diccionario"
    assert "fragment_id" in chunk, "El chunk debe tener fragment_id"
    assert "title" in chunk, "El chunk debe tener title"
    assert "content" in chunk, "El chunk debe tener content"
    assert "topic" in chunk, "El chunk debe tener topic"


@pytest.mark.asyncio
async def test_generate_chunk_content_no_vacio(provider):
    """El contenido narrativo del chunk no debe estar vacío."""
    row_data = "Término: CFDI - Comprobante Fiscal Digital por Internet. Es el formato oficial de facturación electrónica en México."

    chunk = await provider.generate_chunk(row_data=row_data, sheet_name="Glosario")

    assert len(chunk.get("content", "")) >= 50, "El contenido debe tener al menos 50 caracteres"


@pytest.mark.asyncio
async def test_generate_chunk_regimenes_validos(provider):
    """Los regímenes en el chunk son valores del conjunto permitido."""
    row_data = "Concepto: Arrendamiento de inmuebles. Aplica solo a propietarios que rentan. Fundamento: LISR Art. 114."

    chunk = await provider.generate_chunk(row_data=row_data, sheet_name="Regímenes")

    regimenes_validos = {"RESICO", "PFAE", "Arrendamiento", "Todos"}
    regimenes_chunk = set(chunk.get("applicable_regimes", []))

    if regimenes_chunk:
        assert regimenes_chunk.issubset(regimenes_validos), (
            f"Regímenes inválidos en el chunk: {regimenes_chunk - regimenes_validos}"
        )


@pytest.mark.asyncio
async def test_generate_response_devuelve_texto(provider, fragmento_ejemplo):
    """La respuesta de Cora es un texto no vacío."""
    respuesta = await provider.generate_response(
        question="¿Cuál es el límite de ingresos para estar en RESICO?",
        fragments=[fragmento_ejemplo],
        regime="RESICO",
        activity="Servicios profesionales",
        current_date="2026-01-01",
    )

    assert isinstance(respuesta, str), "La respuesta debe ser un string"
    assert len(respuesta) > 20, "La respuesta no debe estar vacía"


@pytest.mark.asyncio
async def test_generate_response_sin_fragmentos(provider):
    """Sin fragmentos relevantes, Cora indica que no tiene información."""
    respuesta = await provider.generate_response(
        question="¿Qué es el impuesto IEPS en bebidas alcohólicas?",
        fragments=[],
        regime="PFAE",
    )

    assert isinstance(respuesta, str)
    assert len(respuesta) > 10


@pytest.mark.asyncio
async def test_provider_model_names(provider):
    """El proveedor reporta los nombres de modelo correctos."""
    assert provider.model_name == settings.generation_model
    assert provider.chunker_model_name == settings.chunker_model


# ─── Tests E2E del Responder (flujo completo: retrieval + generación + log) ──

from app.schemas.query import QueryRequest, QueryResponse
from app.generation.responder import Responder


@pytest.mark.asyncio
async def test_responder_devuelve_query_response():
    """El flujo completo devuelve un QueryResponse válido con contenido real."""
    responder = Responder(top_k=4)
    request = QueryRequest(question="¿Qué es el RESICO y quién puede inscribirse?")
    response = await responder.responder(request)

    assert isinstance(response, QueryResponse)
    assert response.query_id is not None
    assert len(response.answer) > 50
    assert len(response.fragments_used) > 0


@pytest.mark.asyncio
async def test_responder_incluye_metadata():
    """La respuesta incluye modelos y tiempo de respuesta válidos."""
    responder = Responder(top_k=4)
    request = QueryRequest(
        question="¿Cuándo vence mi declaración mensual de IVA?",
        regime="RESICO",
    )
    response = await responder.responder(request)

    assert response.generation_model
    assert response.embedding_model
    assert response.response_time_ms > 0


@pytest.mark.asyncio
async def test_responder_fragmentos_tienen_score_valido():
    """Los fragmentos de la respuesta tienen scores de similitud entre 0 y 1."""
    responder = Responder(top_k=5)
    request = QueryRequest(
        question="¿Qué gastos son deducibles en PFAE?",
        regime="PFAE",
        activity="consultoría",
    )
    response = await responder.responder(request)

    for frag in response.fragments_used:
        assert 0.0 <= frag.similarity_score <= 1.0


@pytest.mark.asyncio
async def test_responder_query_ids_son_unicos():
    """Cada consulta genera un query_id único en BD."""
    responder = Responder(top_k=3)
    r1 = await responder.responder(QueryRequest(question="¿Qué es el RESICO?"))
    r2 = await responder.responder(QueryRequest(question="¿Qué es el PFAE?"))
    assert r1.query_id != r2.query_id


@pytest.mark.asyncio
async def test_responder_arrendamiento_responde_correctamente():
    """Consulta de arrendador recupera fragmentos del régimen correspondiente."""
    responder = Responder(top_k=5)
    request = QueryRequest(
        question="Soy arrendador. ¿Puedo deducir gastos de mantenimiento?",
        regime="Arrendamiento",
    )
    response = await responder.responder(request)

    assert response.answer
    aplica = any(
        "Arrendamiento" in f.applicable_regimes or "Todos" in f.applicable_regimes
        for f in response.fragments_used
    )
    assert aplica, "Al menos un fragmento debe aplicar al régimen Arrendamiento"
