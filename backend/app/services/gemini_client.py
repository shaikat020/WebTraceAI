from __future__ import annotations

import asyncio
from collections import deque
import json
import re
import threading
import time
from typing import Callable, Optional, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from app.config import Settings, get_settings


T = TypeVar("T", bound=BaseModel)
_RATE_LIMITER_REGISTRY_LOCK = threading.Lock()
_RATE_LIMITERS: dict[str, "_SlidingWindowRateLimiter"] = {}


class _SlidingWindowRateLimiter:
    """Thread-safe 60-second sliding-window RPM limiter for Gemini API calls."""

    def __init__(self, window_seconds: float = 60.0):
        self.window_seconds = window_seconds
        self._timestamps: deque[float] = deque()
        self._lock = threading.Lock()

    def acquire(self, max_requests: int) -> None:
        if max_requests <= 0:
            return
        while True:
            wait_seconds = 0.0
            with self._lock:
                now = time.monotonic()
                cutoff = now - self.window_seconds
                while self._timestamps and self._timestamps[0] <= cutoff:
                    self._timestamps.popleft()
                if len(self._timestamps) < max_requests:
                    self._timestamps.append(now)
                    return
                oldest = self._timestamps[0]
                wait_seconds = max(0.05, (oldest + self.window_seconds) - now + 0.05)
            time.sleep(wait_seconds)


def _get_rate_limiter(api_key: str) -> _SlidingWindowRateLimiter:
    normalized = api_key.strip() or "__default__"
    with _RATE_LIMITER_REGISTRY_LOCK:
        limiter = _RATE_LIMITERS.get(normalized)
        if limiter is None:
            limiter = _SlidingWindowRateLimiter()
            _RATE_LIMITERS[normalized] = limiter
        return limiter


class GeminiConfigurationError(RuntimeError):
    """Raised when the Gemini API key is missing or still set to a placeholder."""


class GeminiAPIError(RuntimeError):
    """Raised when a Gemini API request fails or returns invalid output."""


def _strip_json_fences(raw_text: str) -> str:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


class GeminiClient:
    """Thin async-friendly wrapper around the official Google Gen AI Python SDK."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self.model = self.settings.gemini_model
        self.fallback_model = self.settings.gemini_fallback_model.strip()
        self._active_model = self.model
        self._client: Optional[genai.Client] = None

    def _get_client(self) -> genai.Client:
        if not self.settings.is_gemini_configured:
            raise GeminiConfigurationError(
                "GEMINI_API_KEY is not configured. Copy backend/.env.example to backend/.env and add your key."
            )
        if self._client is None:
            has_fallback = bool(self.fallback_model and self.fallback_model != self.model)
            retry_opts = (
                types.HttpRetryOptions(attempts=1)
                if has_fallback
                else types.HttpRetryOptions(attempts=2, initial_delay=0.5, max_delay=1.0)
            )
            self._client = genai.Client(
                api_key=self.settings.gemini_api_key.strip(),
                http_options=types.HttpOptions(timeout=15000, retry_options=retry_opts),
            )
        return self._client

    def _candidate_models(self) -> list[str]:
        models = [self._active_model]
        fallbacks = [m.strip() for m in self.fallback_model.split(",") if m.strip()]
        for m in [self.model, *fallbacks]:
            if m and m not in models:
                models.append(m)
        return models

    @staticmethod
    def _is_rate_limited(exc: Exception) -> bool:
        msg = str(exc).upper()
        return any(
            token in msg
            for token in ("429", "RESOURCE_EXHAUSTED", "RATE LIMIT", "TOO MANY REQUESTS")
        )

    @staticmethod
    def _is_transient_or_unavailable(exc: Exception) -> bool:
        msg = str(exc)
        return any(
            code in msg
            for code in (
                "503",
                "UNAVAILABLE",
                "504",
                "DEADLINE_EXCEEDED",
                "429",
                "RESOURCE_EXHAUSTED",
                "ReadTimeout",
                "timed out",
            )
        )

    @staticmethod
    def _extract_retry_delay_seconds(exc: Exception, default_delay: float) -> float:
        msg = str(exc)
        match = re.search(
            r"(?:retry(?:\s+in|Delay['\"]?\s*:\s*['\"]?))\s*(\d+(?:\.\d+)?)\s*s",
            msg,
            flags=re.IGNORECASE,
        )
        if match:
            try:
                parsed = float(match.group(1))
                return min(max(parsed + 0.5, 0.1), 65.0)
            except ValueError:
                pass
        return min(max(default_delay, 0.0), 65.0)

    def _acquire_rate_limit_slot(self) -> None:
        rpm_limit = getattr(self.settings, "gemini_rpm_limit", 0)
        if rpm_limit > 0:
            _get_rate_limiter(self.settings.gemini_api_key).acquire(rpm_limit)

    def _generate_with_retry(
        self,
        call_fn: Callable[[str], object],
        error_prefix: str,
    ) -> object:
        candidates = self._candidate_models()
        max_retries = max(0, int(getattr(self.settings, "gemini_rate_limit_retries", 0)))
        base_backoff = max(0.0, float(getattr(self.settings, "gemini_rate_limit_backoff_seconds", 15.0)))
        last_exc: Optional[Exception] = None

        for attempt in range(max_retries + 1):
            round_rate_limited = False
            for idx, model_name in enumerate(candidates):
                try:
                    self._acquire_rate_limit_slot()
                    response = call_fn(model_name)
                    self._active_model = model_name
                    return response
                except Exception as exc:
                    last_exc = exc
                    if self._is_rate_limited(exc):
                        round_rate_limited = True
                    if idx + 1 < len(candidates) and self._is_transient_or_unavailable(exc):
                        continue
                    if not (round_rate_limited and attempt < max_retries):
                        raise GeminiAPIError(f"{error_prefix}: {exc}") from exc

            if round_rate_limited and attempt < max_retries and last_exc is not None:
                delay = self._extract_retry_delay_seconds(last_exc, base_backoff * (attempt + 1))
                if delay > 0:
                    time.sleep(delay)
                continue
            break

        raise GeminiAPIError(f"{error_prefix}: {last_exc}") from last_exc

    def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
    ) -> str:
        client = self._get_client()
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
        )
        response = self._generate_with_retry(
            lambda model_name: client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=config,
            ),
            "Gemini text generation failed",
        )

        text = getattr(response, "text", None)
        if not text or not text.strip():
            raise GeminiAPIError("Gemini returned an empty response.")
        return text.strip()

    def generate_json(
        self,
        prompt: str,
        schema_cls: Type[T],
        system_instruction: Optional[str] = None,
        temperature: float = 0.1,
    ) -> T:
        client = self._get_client()
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            response_mime_type="application/json",
            response_schema=schema_cls,
        )
        response = self._generate_with_retry(
            lambda model_name: client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=config,
            ),
            "Gemini structured generation failed",
        )

        parsed = getattr(response, "parsed", None)
        if isinstance(parsed, schema_cls):
            return parsed

        raw_text = getattr(response, "text", None)
        if not raw_text or not raw_text.strip():
            raise GeminiAPIError("Gemini returned an empty JSON response.")

        cleaned = _strip_json_fences(raw_text)
        try:
            data = json.loads(cleaned)
            return schema_cls.model_validate(data)
        except Exception as exc:
            raise GeminiAPIError(f"Failed to parse Gemini JSON into {schema_cls.__name__}: {exc}") from exc

    async def agenerate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
    ) -> str:
        return await asyncio.to_thread(self.generate_text, prompt, system_instruction, temperature)

    async def agenerate_json(
        self,
        prompt: str,
        schema_cls: Type[T],
        system_instruction: Optional[str] = None,
        temperature: float = 0.1,
    ) -> T:
        return await asyncio.to_thread(self.generate_json, prompt, schema_cls, system_instruction, temperature)
