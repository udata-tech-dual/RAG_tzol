"""
Lector del Excel maestro de Base de Conocimiento Fiscal.
Sabe qué hojas van al RAG, cuáles a tablas SQL, y cuáles ignorar.
La estructura del Excel es siempre: filas 1-3 meta, fila 4 headers, fila 5+ datos.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import openpyxl

from app.logging_config import get_logger

logger = get_logger(__name__)

# Hojas que van al RAG — nombre exacto del Excel → nombre limpio para metadatos
HOJAS_RAG: dict[str, str] = {
    "1. Regímenes":             "regimenes",
    "2. Obligaciones":          "obligaciones",
    "3. Cálculo IVA":           "calculo_iva",
    "4. Cálculo ISR":           "calculo_isr",
    "6. Deducibilidad":         "deducibilidad",
    "7. Topes deducción":       "topes_deduccion",
    "9. Actividades especiales":"actividades_especiales",
    "10. Documentos":           "documentos",
    "11. Validaciones SAT":     "validaciones_sat",
    "12. Errores y banderas":   "errores_banderas",
    "13. Consejos permitidos":  "consejos_permitidos",
    "14. Glosario":             "glosario",
    "15. Fuentes legales":      "fuentes_legales",
    "17. IEPS Generalidades":   "ieps_generalidades",
    "18. IEPS Matriz Sectorial":"ieps_matriz_sectorial",
}

# Hojas de datos puros que NO van al RAG
HOJAS_TABLAS: dict[str, str] = {
    "5. Tablas SAT":  "tax_tables",
    "8. Depreciación": "depreciation_rates",
}

# Hojas que se ignoran completamente
HOJAS_IGNORAR = {"📖 Instrucciones", "📅 Control de versiones"}

# Fila donde están los headers (contando desde 1)
FILA_HEADERS = 4
# Primera fila con datos reales
FILA_DATOS_INICIO = 5


@dataclass
class FilaExcel:
    """Representa una fila de datos del Excel con su contexto."""
    sheet_name: str       # Nombre limpio de la hoja (ej: "glosario")
    sheet_name_raw: str   # Nombre exacto en el Excel (ej: "14. Glosario")
    row_number: int       # Número de fila en el Excel
    headers: list[str]    # Nombres de columnas
    values: list          # Valores de la fila
    data: dict            # Diccionario {header: value} ya construido

    def to_text(self) -> str:
        """
        Formatea la fila como texto estructurado para pasarla al chunker.
        Omite columnas vacías o None.
        """
        partes = []
        for header, value in self.data.items():
            if value is not None and str(value).strip() not in ("", "None", "N/A"):
                partes.append(f"{header}: {value}")
        return "\n".join(partes)


class ExcelReader:
    """
    Lee el Excel maestro y produce FilaExcel iterables por hoja.
    No hace chunking ni embeddings — solo lectura limpia de datos.
    """

    def __init__(self, excel_path: str | Path) -> None:
        self.excel_path = Path(excel_path)
        if not self.excel_path.exists():
            raise FileNotFoundError(f"Excel no encontrado: {self.excel_path}")

        self._wb = openpyxl.load_workbook(
            str(self.excel_path),
            read_only=True,
            data_only=True,
        )
        logger.info(
            "Excel cargado.",
            path=str(self.excel_path),
            hojas_total=len(self._wb.sheetnames),
            hojas_rag=len([h for h in self._wb.sheetnames if h in HOJAS_RAG]),
        )

    def hojas_disponibles(self) -> dict:
        """Devuelve un resumen de qué hojas hay y cómo se clasifican."""
        resumen = {"rag": [], "tablas": [], "ignoradas": [], "desconocidas": []}
        for nombre in self._wb.sheetnames:
            if nombre in HOJAS_RAG:
                resumen["rag"].append(nombre)
            elif nombre in HOJAS_TABLAS:
                resumen["tablas"].append(nombre)
            elif nombre in HOJAS_IGNORAR:
                resumen["ignoradas"].append(nombre)
            else:
                resumen["desconocidas"].append(nombre)
        return resumen

    def leer_hoja_rag(self, sheet_name_raw: str) -> Iterator[FilaExcel]:
        """
        Lee todas las filas de datos de una hoja RAG.
        Salta las primeras 3 filas meta y usa la fila 4 como headers.

        Args:
            sheet_name_raw: Nombre exacto de la hoja en el Excel.

        Yields:
            FilaExcel por cada fila de datos no vacía.
        """
        if sheet_name_raw not in HOJAS_RAG:
            raise ValueError(f"'{sheet_name_raw}' no es una hoja RAG conocida.")

        ws = self._wb[sheet_name_raw]
        sheet_name_limpio = HOJAS_RAG[sheet_name_raw]
        headers: list[str] = []
        filas_producidas = 0

        for row_num, row in enumerate(ws.iter_rows(values_only=True), start=1):
            # Fila 4: extraer headers
            if row_num == FILA_HEADERS:
                headers = [str(c).strip() if c else f"col_{i}" for i, c in enumerate(row)]
                continue

            # Filas 1-3: meta, saltar
            if row_num < FILA_DATOS_INICIO:
                continue

            # Filas de datos: saltar si están completamente vacías
            values = list(row)
            if all(v is None or str(v).strip() == "" for v in values):
                continue

            data = {h: v for h, v in zip(headers, values)}

            yield FilaExcel(
                sheet_name=sheet_name_limpio,
                sheet_name_raw=sheet_name_raw,
                row_number=row_num,
                headers=headers,
                values=values,
                data=data,
            )
            filas_producidas += 1

        logger.info(
            "Hoja leída.",
            hoja=sheet_name_raw,
            filas=filas_producidas,
        )

    def leer_todas_hojas_rag(self) -> Iterator[FilaExcel]:
        """
        Lee todas las hojas RAG del Excel en orden.
        Útil para la ingesta completa.

        Yields:
            FilaExcel de todas las hojas RAG disponibles.
        """
        hojas_en_excel = [h for h in self._wb.sheetnames if h in HOJAS_RAG]
        logger.info(f"Iniciando lectura de {len(hojas_en_excel)} hojas RAG.")

        for sheet_name_raw in hojas_en_excel:
            yield from self.leer_hoja_rag(sheet_name_raw)

    def close(self) -> None:
        self._wb.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
