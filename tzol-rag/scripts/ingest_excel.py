"""
CLI para ingestar el Excel maestro al RAG.
Uso:
  python scripts/ingest_excel.py --hoja "14. Glosario"
  python scripts/ingest_excel.py --hoja "14. Glosario" --limpiar
  python scripts/ingest_excel.py --todo
  python scripts/ingest_excel.py --listar
"""

import argparse
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.logging_config import setup_logging, get_logger
from app.ingestion.excel_reader import ExcelReader, HOJAS_RAG
from app.ingestion.pipeline import ingestar_hoja, ingestar_todo
from app.config import settings

setup_logging()
logger = get_logger("ingest_excel")

EXCEL_PATH = "/home/udata/Documentos/Conta_inteligente/Contador_IA_Base_Conocimiento_Fiscal_v1.2.xlsx"


def listar_hojas() -> None:
    """Muestra las hojas disponibles en el Excel y su clasificación."""
    with ExcelReader(EXCEL_PATH) as reader:
        resumen = reader.hojas_disponibles()

    print("\n=== Hojas del Excel maestro ===\n")
    print("Hojas RAG (van a la BD vectorial):")
    for h in resumen["rag"]:
        print(f"  ✓ {h}")

    print("\nHojas de tablas SQL (datos puros, no van al RAG):")
    for h in resumen["tablas"]:
        print(f"  ~ {h}")

    print("\nHojas ignoradas (meta):")
    for h in resumen["ignoradas"]:
        print(f"  - {h}")

    if resumen["desconocidas"]:
        print("\nHojas desconocidas (revisar configuración):")
        for h in resumen["desconocidas"]:
            print(f"  ? {h}")


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingesta el Excel maestro de Base de Conocimiento Fiscal al RAG."
    )
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument(
        "--hoja",
        type=str,
        help='Nombre exacto de la hoja a ingestar. Ej: "14. Glosario"',
    )
    grupo.add_argument(
        "--todo",
        action="store_true",
        help="Ingestar todas las hojas RAG.",
    )
    grupo.add_argument(
        "--listar",
        action="store_true",
        help="Solo listar las hojas disponibles sin ingestar.",
    )
    parser.add_argument(
        "--limpiar",
        action="store_true",
        default=False,
        help="Eliminar fragmentos existentes de la(s) hoja(s) antes de reingestar.",
    )

    args = parser.parse_args()

    if args.listar:
        listar_hojas()
        return

    print(f"\n=== Tzol RAG — Ingesta de Excel ===")
    print(f"Excel: {EXCEL_PATH}")
    print(f"Limpiar antes: {'Sí' if args.limpiar else 'No'}\n")

    if args.hoja:
        # Validar que la hoja existe y es una hoja RAG
        if args.hoja not in HOJAS_RAG:
            print(f"ERROR: '{args.hoja}' no es una hoja RAG conocida.")
            print("Usa --listar para ver las hojas disponibles.")
            sys.exit(1)

        resultado = await ingestar_hoja(
            excel_path=EXCEL_PATH,
            sheet_name_raw=args.hoja,
            limpiar_antes=args.limpiar,
        )
        print(f"\n=== Resultado ===")
        print(f"  Hoja:                  {resultado['hoja']}")
        print(f"  Filas leídas:          {resultado.get('filas_leidas', 0)}")
        print(f"  Fragmentos generados:  {resultado.get('fragmentos_generados', 0)}")
        print(f"  Fragmentos guardados:  {resultado.get('fragmentos_guardados', 0)}")
        print(f"  Modelo embedding:      {resultado.get('embedding_model', '-')}")

    elif args.todo:
        resultado = await ingestar_todo(
            excel_path=EXCEL_PATH,
            limpiar_antes=args.limpiar,
        )
        print(f"\n=== Resultado total ===")
        totales = resultado["totales"]
        print(f"  Filas leídas:          {totales['filas_leidas']}")
        print(f"  Fragmentos generados:  {totales['fragmentos_generados']}")
        print(f"  Fragmentos guardados:  {totales['fragmentos_guardados']}")
        print(f"\n=== Por hoja ===")
        for hoja in resultado["hojas"]:
            if "error" in hoja:
                print(f"  ✗ {hoja['hoja']}: ERROR — {hoja['error']}")
            else:
                print(f"  ✓ {hoja['hoja']}: {hoja.get('fragmentos_guardados', 0)} fragmentos")

    print("\n=== Ingesta completada ===\n")


if __name__ == "__main__":
    asyncio.run(main())
