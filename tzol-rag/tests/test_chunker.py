"""
Tests del chunker y del excel_reader.
Valida la lectura del Excel y la conversión de filas en fragmentos.
"""

import pytest
from pathlib import Path

from app.ingestion.excel_reader import ExcelReader, FilaExcel, HOJAS_RAG
from app.ingestion.chunker import Chunker, _sanitizar_regimenes, _sanitizar_complexity

EXCEL_PATH = Path("/home/udata/Documentos/Conta_inteligente/Contador_IA_Base_Conocimiento_Fiscal_v1.2.xlsx")


# ─── Tests del ExcelReader ────────────────────────────────────────────────────

def test_excel_reader_carga_archivo():
    """El ExcelReader carga el Excel sin errores."""
    with ExcelReader(EXCEL_PATH) as reader:
        resumen = reader.hojas_disponibles()
    assert len(resumen["rag"]) > 0, "Debe haber al menos una hoja RAG"


def test_excel_reader_detecta_hojas_rag():
    """Detecta correctamente las hojas RAG del Excel."""
    with ExcelReader(EXCEL_PATH) as reader:
        resumen = reader.hojas_disponibles()
    hojas_rag = resumen["rag"]
    assert "14. Glosario" in hojas_rag
    assert "1. Regímenes" in hojas_rag


def test_excel_reader_detecta_hojas_tablas():
    """Detecta correctamente las hojas de tablas SQL."""
    with ExcelReader(EXCEL_PATH) as reader:
        resumen = reader.hojas_disponibles()
    assert "5. Tablas SAT" in resumen["tablas"]
    assert "8. Depreciación" in resumen["tablas"]


def test_excel_reader_lee_glosario():
    """Lee filas de la hoja Glosario con datos válidos."""
    with ExcelReader(EXCEL_PATH) as reader:
        filas = list(reader.leer_hoja_rag("14. Glosario"))
    assert len(filas) > 0, "El Glosario debe tener filas de datos"
    primera = filas[0]
    assert isinstance(primera, FilaExcel)
    assert primera.sheet_name == "glosario"
    assert len(primera.headers) > 0
    assert len(primera.data) > 0


def test_excel_reader_fila_tiene_texto():
    """Cada fila del Glosario tiene texto representable."""
    with ExcelReader(EXCEL_PATH) as reader:
        filas = list(reader.leer_hoja_rag("14. Glosario"))
    for fila in filas:
        texto = fila.to_text()
        assert len(texto) > 10, f"Fila {fila.row_number} tiene muy poco texto"


def test_excel_reader_hoja_invalida():
    """Lanzar ValueError al pedir una hoja que no es RAG."""
    with ExcelReader(EXCEL_PATH) as reader:
        with pytest.raises(ValueError, match="no es una hoja RAG"):
            list(reader.leer_hoja_rag("5. Tablas SAT"))


# ─── Tests del Chunker (utilidades) ──────────────────────────────────────────

def test_sanitizar_regimenes_validos():
    """Los regímenes válidos pasan sin modificación."""
    assert _sanitizar_regimenes(["RESICO", "PFAE"]) == ["RESICO", "PFAE"]


def test_sanitizar_regimenes_invalidos():
    """Los regímenes inválidos se filtran y si quedan vacíos retorna Todos."""
    assert _sanitizar_regimenes(["INVALIDO", "OTRO"]) == ["Todos"]


def test_sanitizar_regimenes_mixto():
    """Se conservan solo los regímenes del conjunto permitido."""
    resultado = _sanitizar_regimenes(["RESICO", "INVALIDO"])
    assert resultado == ["RESICO"]


def test_sanitizar_complexity_validos():
    """Los niveles de complejidad válidos pasan sin modificación."""
    assert _sanitizar_complexity("basico") == "basico"
    assert _sanitizar_complexity("intermedio") == "intermedio"
    assert _sanitizar_complexity("avanzado") == "avanzado"


def test_sanitizar_complexity_invalido():
    """Un nivel inválido se convierte a basico."""
    assert _sanitizar_complexity("muy_dificil") == "basico"
    assert _sanitizar_complexity(None) == "basico"


# ─── Tests del Chunker (integración con Claude) ───────────────────────────────

@pytest.mark.asyncio
async def test_chunker_genera_fragmento_de_glosario():
    """El chunker convierte una fila real del Glosario en un FragmentCreate."""
    with ExcelReader(EXCEL_PATH) as reader:
        filas = list(reader.leer_hoja_rag("14. Glosario"))

    assert len(filas) > 0
    primera_fila = filas[0]

    chunker = Chunker()
    fragmento = await chunker.chunk_fila(primera_fila)

    assert fragmento is not None, "El chunker debe producir un fragmento"
    assert len(fragmento.fragment_id) > 5
    assert len(fragmento.title) > 3
    assert len(fragmento.content) >= 50
    assert fragmento.source_sheet == "14. Glosario"
    assert fragmento.source_row == primera_fila.row_number


@pytest.mark.asyncio
async def test_chunker_fragment_id_unico_por_fila():
    """Dos filas distintas producen fragment_ids distintos."""
    with ExcelReader(EXCEL_PATH) as reader:
        filas = list(reader.leer_hoja_rag("14. Glosario"))

    assert len(filas) >= 2
    chunker = Chunker()

    frag1 = await chunker.chunk_fila(filas[0])
    frag2 = await chunker.chunk_fila(filas[1])

    assert frag1 is not None and frag2 is not None
    assert frag1.fragment_id != frag2.fragment_id, "Los fragment_ids deben ser únicos"
