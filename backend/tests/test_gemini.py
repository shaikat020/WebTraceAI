import asyncio
from types import SimpleNamespace
import pytest
from pydantic import BaseModel

from app.config import Settings
from app.services.gemini_client import GeminiClient, GeminiConfigurationError


class SampleReply(BaseModel):
    topic: str
    count: int


def test_missing_api_key_raises_configuration_error():
    settings = Settings(gemini_api_key="", _env_file=None)
    client = GeminiClient(settings=settings)
    with pytest.raises(GeminiConfigurationError):
        client.generate_text("Hello")


def test_generate_json_parses_fenced_json():
    settings = Settings(gemini_api_key="dummy-test-key", _env_file=None)
    gemini = GeminiClient(settings=settings)

    class FakeModels:
        def generate_content(self, model, contents, config):
            return SimpleNamespace(text='```json\n{"topic": "hosting", "count": 3}\n```', parsed=None)

    gemini._client = SimpleNamespace(models=FakeModels())
    result = asyncio.run(gemini.agenerate_json("Test prompt", SampleReply))
    assert result.topic == "hosting"
    assert result.count == 3


def test_generate_text_returns_trimmed_text():
    settings = Settings(gemini_api_key="dummy-test-key", _env_file=None)
    gemini = GeminiClient(settings=settings)

    class FakeModels:
        def generate_content(self, model, contents, config):
            return SimpleNamespace(text="  Verified summary.  ")

    gemini._client = SimpleNamespace(models=FakeModels())
    result = asyncio.run(gemini.agenerate_text("Summarize"))
    assert result == "Verified summary."


def test_generate_json_falls_back_on_503():
    settings = Settings(
        gemini_api_key="dummy-test-key",
        gemini_model="gemini-3.8-flash",
        gemini_fallback_model="gemini-2.5-flash",
        _env_file=None,
    )
    gemini = GeminiClient(settings=settings)
    called_models = []

    class FakeModels:
        def generate_content(self, model, contents, config):
            called_models.append(model)
            if model == "gemini-3.8-flash":
                raise RuntimeError("503 UNAVAILABLE. high demand")
            return SimpleNamespace(text='{"topic": "fallback", "count": 1}', parsed=None)

    gemini._client = SimpleNamespace(models=FakeModels())
    result = asyncio.run(gemini.agenerate_json("Test prompt", SampleReply))
    assert called_models == ["gemini-3.8-flash", "gemini-2.5-flash"]
    assert result.topic == "fallback"

    # Subsequent calls stick to the working fallback model instead of hitting 503 again
    result2 = asyncio.run(gemini.agenerate_json("Test prompt 2", SampleReply))
    assert called_models == ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-2.5-flash"]
    assert result2.topic == "fallback"
