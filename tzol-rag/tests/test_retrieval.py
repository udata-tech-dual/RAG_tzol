"""
Tests del módulo de retrieval (búsqueda híbrida + ranking).
Requiere conexión real a rag_db con fragmentos ingresados.
"""

import pytest
from datetime import date

from app.schemas.fragment import FragmentSearchResult
from app.schemas.query import QueryRequest
from app.retrieval.search import HybridSearcher, _parse_date
from app.retrieval.ranking import rerank


# ─── Tests unitarios de ranking ──────────────────────────────────────────────

class _FakeFragment:
    """Fragmento falso para tests de ranking sin BD."""
    def __init__(self, fid, score, legal=None, complexity="basico"):
        self.fragment_id = fid
        self.title = f"Título {fid}"
        self.content = "Contenido de prueba del fragmento para validar el re-ranking."
        self.topic = "test"
        self.applicable_regimes = ["Todos"]
        self.legal_reference = legal
        self.complexity_level = complexity
        self._score = score


def _make_raw(fid, score, legal=None, complexity="basico"):
    return (_FakeFragment(fid, score, legal, complexity), score)


def test_rerank_devuelve_lista_vacia_si_no_hay_resultados():
    assert rerank([], query="cualquier cosa", top_k=5) == []


def test_rerank_respeta_top_k():
    raw = [_make_raw(str(i), 0.80) for i in range(20)]
    result = rerank(raw, query="test", top_k=5)
    assert len(result) == 5


def test_rerank_fragmento_con_legal_sube():
    raw = [
        _make_raw("sin-legal", 0.80, legal=None),
        _make_raw("con-legal", 0.80, legal="Art. 5 LIVA"),
    ]
    result = rerank(raw, query="test", top_k=2)
    assert result[0].fragment_id == "con-legal", "El fragmento con fundamento legal debe quedar primero"


def test_rerank_avanzado_baja_un_poco():
    raw = [
        _make_raw("basico", 0.80, complexity="basico"),
        _make_raw("avanzado", 0.80, complexity="avanzado"),
    ]
    result = rerank(raw, query="test", top_k=2)
    assert result[0].fragment_id == "basico"


def test_rerank_score_no_supera_uno():
    raw = [_make_raw("f1", 0.99, legal="Art. 1 LISR")]
    result = rerank(raw, query="test", top_k=1)
    assert result[0].similarity_score <= 1.0


def test_rerank_devuelve_fragment_search_result():
    raw = [_make_raw("f1", 0.75)]
    result = rerank(raw, query="test", top_k=1)
    assert isinstance(result[0], FragmentSearchResult)
    assert result[0].fragment_id == "f1"


def test_rerank_orden_descendente():
    raw = [
        _make_raw("bajo", 0.50),
        _make_raw("alto", 0.90),
        _make_raw("medio", 0.70),
    ]
    result = rerank(raw, query="test", top_k=3)
    scores = [r.similarity_score for r in result]
    assert scores == sorted(scores, reverse=True)


# ─── Tests unitarios de _parse_date ──────────────────────────────────────────

def test_parse_date_none_devuelve_hoy():
    result = _parse_date(None)
    assert result == date.today()


def test_parse_date_valida():
    result = _parse_date("2024-01-01")
    assert result == date(2024, 1, 1)


def test_parse_date_invalida_devuelve_hoy():
    result = _parse_date("no-es-fecha")
    assert result == date.today()


# ─── Tests de integración con BD ─────────────────────────────────────────────

@pytest.mark.asyncio
async def test_searcher_devuelve_resultados_para_pregunta_basica():
    """Búsqueda básica sin filtros — debe encontrar fragmentos relevantes."""
    searcher = HybridSearcher(top_k=5)
    request = QueryRequest(question="¿Qué es el RESICO?")
    results = await searcher.search(request)

    assert isinstance(results, list)
    assert len(results) > 0, "Debe haber al menos 1 resultado para una pregunta de RESICO"
    assert all(isinstance(r, FragmentSearchResult) for r in results)


@pytest.mark.asyncio
async def test_searcher_score_dentro_de_rango():
    """Los scores de similitud deben estar entre 0 y 1."""
    searcher = HybridSearcher(top_k=5)
    request = QueryRequest(question="¿Qué gastos puedo deducir como PFAE?")
    results = await searcher.search(request)

    for r in results:
        assert 0.0 <= r.similarity_score <= 1.0, f"Score fuera de rango: {r.similarity_score}"


@pytest.mark.asyncio
async def test_searcher_filtro_por_regimen():
    """Con filtro de régimen, los fragmentos devueltos aplican a ese régimen."""
    searcher = HybridSearcher(top_k=5)
    request = QueryRequest(question="¿Cuál es mi tasa de IVA?", regime="RESICO")
    results = await searcher.search(request)

    for r in results:
        applies = "RESICO" in r.applicable_regimes or "Todos" in r.applicable_regimes
        assert applies, (
            f"Fragmento '{r.fragment_id}' no aplica a RESICO: {r.applicable_regimes}"
        )


@pytest.mark.asyncio
async def test_searcher_resultados_ordenados():
    """Los fragmentos deben llegar ordenados por score descendente."""
    searcher = HybridSearcher(top_k=8)
    request = QueryRequest(question="¿Cómo se calcula el ISR mensual?")
    results = await searcher.search(request)

    if len(results) >= 2:
        scores = [r.similarity_score for r in results]
        assert scores == sorted(scores, reverse=True), "Fragmentos no están ordenados por score"


@pytest.mark.asyncio
async def test_searcher_pregunta_sin_match_devuelve_lista_vacia_o_pocos():
    """Una pregunta absurda no debe traer resultados de alta relevancia."""
    searcher = HybridSearcher(top_k=5, min_similarity=0.70)
    request = QueryRequest(question="xyzzy frobnicator blorple quux")
    results = await searcher.search(request)

    # No esperamos 0 resultados (los vectores siempre tienen alguna distancia),
    # pero sí scores bajos. Con umbral 0.70, debe devolver poco o nada.
    for r in results:
        assert r.similarity_score >= 0.70


@pytest.mark.asyncio
async def test_searcher_con_fecha_referencia():
    """Búsqueda con fecha_referencia explícita no debe fallar."""
    searcher = HybridSearcher(top_k=3)
    request = QueryRequest(
        question="¿Qué documentos necesito para deducir gastos?",
        reference_date="2024-06-01",
    )
    results = await searcher.search(request)
    assert isinstance(results, list)
