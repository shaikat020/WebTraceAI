"""Live end-to-end verification script using real search/URLs, Playwright, and Gemini.

Usage (from backend/, after configuring GEMINI_API_KEY in backend/.env):
    .\\.venv\\Scripts\\python.exe tests\\verify_e2e_live.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings
from app.schemas.research import ResearchRequest
from app.services.orchestrator import ResearchOrchestrator


async def main() -> int:
    settings = get_settings()
    if not settings.is_gemini_configured:
        print("ERROR: GEMINI_API_KEY is not configured in backend/.env.")
        return 1

    orchestrator = ResearchOrchestrator(settings=settings)
    req = ResearchRequest(
        question="What is Python's latest stable release series mentioned on Python.org, and what is the site's main purpose?",
        urls=["https://www.python.org/"],
        max_pages=2,
    )
    task = orchestrator.create_task(req, user_id="e2e-verify")
    print(f"Started live task {task.task_id} (model={settings.gemini_model}, fallback={settings.gemini_fallback_model})...")

    seen_progress = 0
    for _ in range(240):
        current = orchestrator.get_task(task.task_id, user_id="e2e-verify")
        if current:
            while seen_progress < len(current.progress):
                ev = current.progress[seen_progress]
                print(f"  [{ev.step}] ({ev.status}) {ev.message}", flush=True)
                seen_progress += 1
            if current.status.value in {"completed", "failed"}:
                break
        await asyncio.sleep(0.5)
    else:
        print("ERROR: Timed out waiting for live research task after 120s.")
        return 1

    print(f"\nStatus: {current.status.value}")
    if current.error:
        print(f"Error: {current.error}")
        return 1

    print("\n--- Final Answer ---")
    print(current.answer)

    print("\n--- Verified Evidence ---")
    for ev in current.evidence:
        print(f"- Verified={ev.verified} | Fact={ev.fact}")
        print(f"  Quote=\"{ev.quote}\"")
        print(f"  Source={ev.source_url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
