"""
Script de prueba manual para Cora.
Lanza una consulta completa al RAG y muestra la respuesta en consola.

Uso:
  python scripts/test_query.py --pregunta "¿Qué es el RESICO?"
  python scripts/test_query.py --pregunta "¿Cuándo debo pagar IVA?" --regimen RESICO
  python scripts/test_query.py --pregunta "..." --regimen PFAE --actividad "consultoría"
  python scripts/test_query.py --demo   # Lanza 5 preguntas de ejemplo
"""

import argparse
import asyncio
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.logging_config import setup_logging
from app.generation.responder import Responder
from app.schemas.query import QueryRequest

setup_logging()

PREGUNTAS_DEMO = [
    {
        "pregunta": "¿Qué es el RESICO y quiénes pueden tributar en él?",
        "regimen": None,
        "actividad": None,
    },
    {
        "pregunta": "¿Qué gastos puedo deducir como PFAE?",
        "regimen": "PFAE",
        "actividad": "consultoría de software",
    },
    {
        "pregunta": "¿Cómo calculo el IVA que debo pagar este mes?",
        "regimen": "RESICO",
        "actividad": "venta de ropa",
    },
    {
        "pregunta": "Tengo un departamento en renta. ¿Qué documentos necesito?",
        "regimen": "Arrendamiento",
        "actividad": "arrendamiento de inmueble",
    },
    {
        "pregunta": "¿Qué pasa si no presento mi declaración mensual a tiempo?",
        "regimen": None,
        "actividad": None,
    },
]


def _print_separador(char="─", ancho=70):
    print(char * ancho)


def _imprimir_respuesta(response, tiempo_total_ms: int | None = None):
    _print_separador("═")
    print(f"🔵 PREGUNTA: {response.question}")
    _print_separador()
    print(f"\n💬 CORA RESPONDE:\n")
    print(response.answer)
    _print_separador()
    print(f"\n📚 FRAGMENTOS USADOS ({len(response.fragments_used)}):")
    for i, frag in enumerate(response.fragments_used, 1):
        ref = f"  [{frag.legal_reference}]" if frag.legal_reference else ""
        print(f"  {i}. [{frag.similarity_score:.3f}] {frag.title}{ref}")
    _print_separador()
    print(f"   Modelo generación: {response.generation_model}")
    print(f"   Modelo embedding:  {response.embedding_model}")
    print(f"   Tiempo respuesta:  {response.response_time_ms} ms")
    if tiempo_total_ms:
        print(f"   Tiempo total:      {tiempo_total_ms} ms")
    print(f"   Query ID:          {response.query_id}")
    _print_separador("═")
    print()


async def consultar(pregunta: str, regimen: str | None, actividad: str | None) -> None:
    request = QueryRequest(
        question=pregunta,
        regime=regimen,
        activity=actividad,
    )

    print(f"\n⏳ Procesando consulta...")
    t0 = time.monotonic()
    responder = Responder(top_k=6)
    response = await responder.responder(request)
    t_total = int((time.monotonic() - t0) * 1000)

    _imprimir_respuesta(response, t_total)


async def demo() -> None:
    print("\n" + "═" * 70)
    print("  TZOL RAG — DEMO DE CONSULTAS")
    print("  Cora, asistente fiscal de Tzol")
    print("═" * 70 + "\n")

    responder = Responder(top_k=6)

    for idx, caso in enumerate(PREGUNTAS_DEMO, 1):
        print(f"\n[{idx}/{len(PREGUNTAS_DEMO)}] Consultando...")
        request = QueryRequest(
            question=caso["pregunta"],
            regime=caso["regimen"],
            activity=caso["actividad"],
        )
        t0 = time.monotonic()
        response = await responder.responder(request)
        t_total = int((time.monotonic() - t0) * 1000)
        _imprimir_respuesta(response, t_total)

        if idx < len(PREGUNTAS_DEMO):
            print("⏳ Esperando 2 segundos antes de la siguiente consulta...\n")
            await asyncio.sleep(2)

    print("\n✅ Demo completado.\n")


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Consulta a Cora — asistente fiscal de Tzol RAG."
    )
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument(
        "--pregunta",
        type=str,
        help="Pregunta a Cora.",
    )
    grupo.add_argument(
        "--demo",
        action="store_true",
        help="Lanza 5 preguntas de ejemplo predefinidas.",
    )
    parser.add_argument(
        "--regimen",
        type=str,
        default=None,
        choices=["RESICO", "PFAE", "Arrendamiento"],
        help="Régimen fiscal del usuario.",
    )
    parser.add_argument(
        "--actividad",
        type=str,
        default=None,
        help="Giro o actividad económica del usuario.",
    )

    args = parser.parse_args()

    if args.demo:
        await demo()
    else:
        await consultar(args.pregunta, args.regimen, args.actividad)


if __name__ == "__main__":
    asyncio.run(main())
