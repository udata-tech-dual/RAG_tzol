"""
Re-ranking de fragmentos recuperados.

El vector search ya ordena por similitud coseno, pero aplicamos un boost
adicional a fragmentos con fundamento legal explícito (más confiables para
respuestas fiscales) y penalizamos los de complejidad avanzada cuando la
pregunta es genérica. El resultado final sigue ordenado por score.
"""

from app.models import Fragment
from app.schemas.fragment import FragmentSearchResult

# Cuánto subir el score de fragmentos que tienen fundamento legal
_LEGAL_REFERENCE_BOOST = 0.03

# Penalización a fragmentos avanzados (evita que aparezcan primero en
# consultas generales donde el usuario necesita respuesta simple)
_ADVANCED_PENALTY = 0.02


def rerank(
    raw_results: list[tuple[Fragment, float]],
    query: str,
    top_k: int = 10,
) -> list[FragmentSearchResult]:
    """
    Aplica re-scoring y devuelve los top_k mejores como FragmentSearchResult.

    Args:
        raw_results: Lista (Fragment, similarity_score) del repositorio.
        query:       Pregunta original (reservada para extensiones futuras).
        top_k:       Cuántos resultados devolver.

    Returns:
        Lista de FragmentSearchResult ordenada por score final, limitada a top_k.
    """
    if not raw_results:
        return []

    scored: list[tuple[FragmentSearchResult, float]] = []

    for frag, base_score in raw_results:
        adjusted = base_score

        # Boost por fundamento legal explícito
        if frag.legal_reference:
            adjusted += _LEGAL_REFERENCE_BOOST

        # Penalización leve por complejidad alta (favorece respuestas accesibles)
        if frag.complexity_level == "avanzado":
            adjusted -= _ADVANCED_PENALTY

        # Clamp al rango [0, 1]
        adjusted = max(0.0, min(1.0, adjusted))
        adjusted = round(adjusted, 4)

        result = FragmentSearchResult(
            fragment_id=frag.fragment_id,
            title=frag.title,
            content=frag.content,
            topic=frag.topic,
            applicable_regimes=frag.applicable_regimes or [],
            legal_reference=frag.legal_reference,
            complexity_level=frag.complexity_level,
            similarity_score=adjusted,
        )
        scored.append((result, adjusted))

    # Ordenar por score final descendente
    scored.sort(key=lambda x: x[1], reverse=True)

    return [r for r, _ in scored[:top_k]]
