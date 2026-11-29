"""Standalone live Gemini connectivity test.

Usage (from backend/):
    .\\.venv\\Scripts\\python.exe tests\\verify_gemini.py
"""

import sys
from pathlib import Path
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings
from app.services.gemini_client import GeminiClient


class PingResponse(BaseModel):
    ok: bool
    message: str


def main() -> int:
    settings = get_settings()
    if not settings.is_gemini_configured:
        print("ERROR: GEMINI_API_KEY is not set in backend/.env.")
        return 1

    client = GeminiClient(settings=settings)
    print(f"Testing Gemini model: {settings.gemini_model}")
    result = client.generate_json(
        prompt="Return ok=true and a short confirmation message saying Gemini is ready.",
        schema_cls=PingResponse,
    )
    print("Structured JSON response:", result.model_dump())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
