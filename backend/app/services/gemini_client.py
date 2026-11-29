from __future__ import annotations

import asyncio
import json
import re
from typing import Optional, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from app.config import Settings, get_settings


T = TypeVar("T", bound=BaseModel)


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
        candidates = self._candidate_models()
        last_exc: Optional[Exception] = None
        response = None
        for idx, model_name in enumerate(candidates):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config,
                )
                self._active_model = model_name
                break
            except Exception as exc:
                last_exc = exc
                if idx + 1 < len(candidates) and self._is_transient_or_unavailable(exc):
                    continue
                raise GeminiAPIError(f"Gemini text generation failed: {exc}") from exc

        if response is None:
            raise GeminiAPIError(f"Gemini text generation failed: {last_exc}") from last_exc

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
        candidates = self._candidate_models()
        last_exc: Optional[Exception] = None
        response = None
        for idx, model_name in enumerate(candidates):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config,
                )
                self._active_model = model_name
                break
            except Exception as exc:
                last_exc = exc
                if idx + 1 < len(candidates) and self._is_transient_or_unavailable(exc):
                    continue
                raise GeminiAPIError(f"Gemini structured generation failed: {exc}") from exc

        if response is None:
            raise GeminiAPIError(f"Gemini structured generation failed: {last_exc}") from last_exc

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
