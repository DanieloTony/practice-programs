import pytest
from app.services.embeddings import GeminiEmbeddingProvider

class DummyResult(dict):
    def __init__(self):
        super().__init__()
        self['embedding'] = [0.1] * 768

def dummy_embed_content(*args, **kwargs):
    return DummyResult()

@pytest.fixture
def mock_genai(monkeypatch):
    import sys
    from types import ModuleType

    # Create mock module
    mock_module = ModuleType("google.generativeai")
    mock_module.configure = lambda *args, **kwargs: None
    mock_module.embed_content = dummy_embed_content

    # Insert into sys.modules
    sys.modules["google"] = ModuleType("google")
    sys.modules["google.generativeai"] = mock_module

    yield mock_module

    # Cleanup
    del sys.modules["google"]
    del sys.modules["google.generativeai"]

def test_gemini_embedding_provider_embed_query(mock_genai, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy_key")
    provider = GeminiEmbeddingProvider(api_key="dummy")

    res = provider.embed_query("test query")
    assert isinstance(res, list)
    assert len(res) == 768
    assert res[0] == 0.1

def test_gemini_embedding_provider_embed_documents(mock_genai, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy_key")
    provider = GeminiEmbeddingProvider(api_key="dummy")
    res = provider.embed_documents(["doc 1", "doc 2"])

    assert isinstance(res, list)
    assert len(res) == 2
    assert len(res[0]) == 768
