import pytest
from app.engines.rag_engine import RAGEngine
from app.core.config import get_settings

def test_rag_engine_initialization():
    settings = get_settings()
    engine = RAGEngine(settings=settings)
    assert engine.vector_db is None

def test_retrieve_no_db():
    settings = get_settings()
    engine = RAGEngine(settings=settings)
    results = engine.retrieve("test")
    assert results == []
