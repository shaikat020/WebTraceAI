import asyncio
from types import SimpleNamespace
import pytest
from pydantic import BaseModel

from app.config import Settings
from app.services import gemini_client
from app.services.gemini_client import GeminiAPIError, GeminiClient, GeminiConfigurationError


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


def test_generate_text_retries_after_429_rate_limit(monkeypatch):
    sleeps = []
    monkeypatch.setattr(gemini_client.time, "sleep", lambda s: sleeps.append(s))

    settings = Settings(
        gemini_api_key="rate-limit-retry-key",
        gemini_model="gemini-3.5-flash-lite",
        gemini_fallback_model="gemini-3.5-flash-lite",
        gemini_rpm_limit=0,
        gemini_rate_limit_retries=2,
        gemini_rate_limit_backoff_seconds=5.0,
        _env_file=None,
    )
    gemini = GeminiClient(settings=settings)
    attempts = 0

    class FakeModels:
        def generate_content(self, model, contents, config):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise RuntimeError("429 RESOURCE_EXHAUSTED. Please retry in 12s.")
            return SimpleNamespace(text="Recovered after rate limit.")

    gemini._client = SimpleNamespace(models=FakeModels())
    result = gemini.generate_text("Retry test")

    assert result == "Recovered after rate limit."
    assert attempts == 2
    assert sleeps == [12.5]


def test_generate_text_raises_after_exhausting_429_retries(monkeypatch):
    sleeps = []
    monkeypatch.setattr(gemini_client.time, "sleep", lambda s: sleeps.append(s))

    settings = Settings(
        gemini_api_key="rate-limit-exhaust-key",
        gemini_model="gemini-3.5-flash-lite",
        gemini_fallback_model="gemini-3.5-flash-lite",
        gemini_rpm_limit=0,
        gemini_rate_limit_retries=1,
        gemini_rate_limit_backoff_seconds=4.0,
        _env_file=None,
    )
    gemini = GeminiClient(settings=settings)

    class FakeModels:
        def generate_content(self, model, contents, config):
            raise RuntimeError("429 RESOURCE_EXHAUSTED")

    gemini._client = SimpleNamespace(models=FakeModels())
    with pytest.raises(GeminiAPIError, match="429 RESOURCE_EXHAUSTED"):
        gemini.generate_text("Always 429")

    assert sleeps == [4.0]


def test_sliding_window_rpm_limiter_sleeps_when_limit_reached(monkeypatch):
    clock = [100.0]
    sleeps = []

    def fake_monotonic():
        return clock[0]

    def fake_sleep(seconds):
        sleeps.append(seconds)
        clock[0] += seconds

    monkeypatch.setattr(gemini_client.time, "monotonic", fake_monotonic)
    monkeypatch.setattr(gemini_client.time, "sleep", fake_sleep)

    settings = Settings(
        gemini_api_key="rpm-window-test-key",
        gemini_model="gemini-3.5-flash-lite",
        gemini_fallback_model="",
        gemini_rpm_limit=2,
        _env_file=None,
    )
    gemini = GeminiClient(settings=settings)

    class FakeModels:
        def generate_content(self, model, contents, config):
            return SimpleNamespace(text="ok")

    gemini._client = SimpleNamespace(models=FakeModels())

    assert gemini.generate_text("1") == "ok"
    assert gemini.generate_text("2") == "ok"
    assert sleeps == []

    # 3rd call inside the 60s window waits until the oldest request ages out
    assert gemini.generate_text("3") == "ok"
    assert len(sleeps) == 1
    assert sleeps[0] == pytest.approx(60.05, rel=1e-3)
