"""
Tests del proveedor de embeddings OpenAI.
Valida: conexión a la API, dimensiones del vector, y batch processing.
"""

import pytest
import asyncio

from app.embeddings.base import get_embedding_provider
from app.embeddings.openai_provider import OpenAIEmbeddingProvider
from app.config import settings


@pytest.fixture
def provider() -> OpenAIEmbeddingProvider:
    return get_embedding_provider()


@pytest.mark.asyncio
async def test_embed_one_devuelve_vector(provider):
    """El embedding de un texto devuelve una lista de floats no vacía."""
    texto = "¿Cuánto puedo ganar en RESICO sin pagar ISR?"
    vector = await provider.embed_one(texto)

    assert isinstance(vector, list), "El embedding debe ser una lista"
    assert len(vector) > 0, "El vector no debe estar vacío"
    assert all(isinstance(v, float) for v in vector), "Todos los elementos deben ser floats"


@pytest.mark.asyncio
async def test_embed_one_dimensiones_correctas(provider):
    """El vector generado tiene exactamente las dimensiones configuradas en .env."""
    texto = "Obligaciones fiscales del régimen de arrendamiento"
    vector = await provider.embed_one(texto)

    assert len(vector) == settings.embedding_dimensions, (
        f"Se esperaban {settings.embedding_dimensions} dimensiones, "
        f"se obtuvieron {len(vector)}"
    )


@pytest.mark.asyncio
async def test_embed_batch_devuelve_misma_cantidad(provider):
    """El batch devuelve exactamente un vector por cada texto de entrada."""
    textos = [
        "Deducción de gastos médicos en personas físicas",
        "Límite anual de ingresos RESICO 2024",
        "Cálculo del IVA en servicios profesionales",
    ]
    vectores = await provider.embed_batch(textos)

    assert len(vectores) == len(textos), (
        f"Se esperaban {len(textos)} vectores, se obtuvieron {len(vectores)}"
    )


@pytest.mark.asyncio
async def test_embed_batch_dimensiones_uniformes(provider):
    """Todos los vectores del batch tienen las mismas dimensiones."""
    textos = [
        "ISR mensual para PFAE",
        "Comprobantes fiscales CFDI 4.0",
        "Deducciones personales permitidas",
    ]
    vectores = await provider.embed_batch(textos)

    for i, v in enumerate(vectores):
        assert len(v) == settings.embedding_dimensions, (
            f"Vector {i} tiene {len(v)} dimensiones, se esperaban {settings.embedding_dimensions}"
        )


@pytest.mark.asyncio
async def test_embed_batch_vacio(provider):
    """Un batch vacío devuelve lista vacía sin errores."""
    vectores = await provider.embed_batch([])
    assert vectores == []


@pytest.mark.asyncio
async def test_provider_model_name(provider):
    """El proveedor reporta el modelo correcto."""
    assert provider.model_name == settings.embedding_model


@pytest.mark.asyncio
async def test_provider_dimensions(provider):
    """El proveedor reporta las dimensiones correctas."""
    assert provider.dimensions == settings.embedding_dimensions
