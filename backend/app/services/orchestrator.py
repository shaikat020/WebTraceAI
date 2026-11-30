from __future__ import annotations

import asyncio
import json
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import AsyncGenerator, Callable, Optional

from app.agent.answer_generator import AnswerGenerator
from app.agent.browser import PageContent, WebBrowser, normalize_url, validate_public_url
from app.agent.extractor import FactExtractor
from app.agent.planner import ResearchPlanner
from app.agent.search import SearchProvider, get_search_provider
from app.agent.verifier import EvidenceVerifier
from app.config import Settings, get_settings
from app.schemas.research import (
    EvidenceItem,
    ProgressEvent,
    ResearchRequest,
    ResearchTaskResponse,
    SourceSummary,
    TaskStatus,
)
from app.services.gemini_client import GeminiClient
from app.services.storage import ResearchStorage


class ResearchOrchestrator:
    """Coordinates planning, web search, Playwright browsing, extraction, verification, and answering."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        storage: Optional[ResearchStorage] = None,
        gemini_client: Optional[GeminiClient] = None,
        search_provider: Optional[SearchProvider] = None,
        browser_factory: Optional[Callable[[int, int, int], WebBrowser]] = None,
    ):
        self.settings = settings or get_settings()
        self.storage = storage or ResearchStorage(self.settings.resolved_database_path)
        self.storage.init_db()

        self.gemini = gemini_client or GeminiClient(self.settings)
        self.search_provider = search_provider or get_search_provider(self.settings.search_provider)
        self.browser_factory = browser_factory or (
            lambda timeout_ms, max_pages, max_nav_steps: WebBrowser(
                timeout_ms=timeout_ms,
                max_pages=max_pages,
                max_nav_steps=max_nav_steps,
            )
        )

        self.planner = ResearchPlanner(self.gemini)
        self.extractor = FactExtractor(self.gemini)
        self.verifier = EvidenceVerifier(self.gemini)
        self.answer_generator = AnswerGenerator(self.gemini)

        self._tasks: dict[str, ResearchTaskResponse] = {}
        self._subscribers: dict[str, list[asyncio.Queue]] = defaultdict(list)
        self._background_tasks: set[asyncio.Task] = set()

    def create_task(self, request: ResearchRequest, user_id: str = "default") -> ResearchTaskResponse:
        now = datetime.now(timezone.utc)
        task_id = uuid.uuid4().hex[:12]
        task = ResearchTaskResponse(
            task_id=task_id,
            user_id=user_id,
            question=request.question.strip(),
            urls=[u.strip() for u in request.urls if u.strip()],
            status=TaskStatus.PENDING,
            progress=[
                ProgressEvent(
                    step="queued",
                    message="Research task queued.",
                    status="info",
                    timestamp=now,
                )
            ],
            created_at=now,
            updated_at=now,
        )
        self._tasks[task_id] = task
        self.storage.save_task(task)

        bg = asyncio.create_task(self._run_task(task_id, request))
        self._background_tasks.add(bg)
        bg.add_done_callback(self._background_tasks.discard)
        return task

    def get_task(self, task_id: str, user_id: str) -> Optional[ResearchTaskResponse]:
        cached = self._tasks.get(task_id)
        if cached is not None:
            return cached if cached.user_id == user_id else None
        stored = self.storage.get_task(task_id, user_id=user_id)
        if stored is not None:
            self._tasks[task_id] = stored
        return stored

    def list_tasks(self, user_id: str, limit: int = 25) -> list[ResearchTaskResponse]:
        return self.storage.list_tasks(user_id=user_id, limit=limit)

    def delete_task(self, task_id: str, user_id: str) -> bool:
        cached = self._tasks.get(task_id)
        if cached is not None and cached.user_id != user_id:
            return False
        deleted = self.storage.delete_task(task_id, user_id=user_id)
        if deleted:
            self._tasks.pop(task_id, None)
            self._subscribers.pop(task_id, None)
        return deleted

    def _emit_progress(self, task_id: str, step: str, message: str, status: str = "info") -> None:
        task = self._tasks[task_id]
        event = ProgressEvent(step=step, message=message, status=status)
        task.progress.append(event)
        task.updated_at = datetime.now(timezone.utc)
        self.storage.save_task(task)
        self._notify_subscribers(task_id, {"type": "progress", "event": event.model_dump(mode="json")})

    def _notify_subscribers(self, task_id: str, payload: dict) -> None:
        for queue in list(self._subscribers.get(task_id, [])):
            queue.put_nowait(payload)

    async def subscribe(self, task_id: str, user_id: str) -> AsyncGenerator[str, None]:
        """Yield Server-Sent Events for a research task until completion or failure."""
        task = self.get_task(task_id, user_id=user_id)
        if task is None:
            yield f"event: error\ndata: {json.dumps({'message': 'Task not found'})}\n\n"
            return

        queue: asyncio.Queue = asyncio.Queue()
        self._subscribers[task_id].append(queue)
        try:
            # Replay existing progress events
            for ev in task.progress:
                yield f"event: progress\ndata: {json.dumps(ev.model_dump(mode='json'))}\n\n"

            if task.status in {TaskStatus.COMPLETED, TaskStatus.FAILED}:
                yield f"event: done\ndata: {json.dumps(task.model_dump(mode='json'))}\n\n"
                return

            while True:
                msg = await queue.get()
                if msg["type"] == "progress":
                    yield f"event: progress\ndata: {json.dumps(msg['event'])}\n\n"
                elif msg["type"] == "done":
                    yield f"event: done\ndata: {json.dumps(msg['task'])}\n\n"
                    break
        finally:
            if queue in self._subscribers.get(task_id, []):
                self._subscribers[task_id].remove(queue)

    async def _run_task(self, task_id: str, request: ResearchRequest) -> None:
        task = self._tasks[task_id]
        task.status = TaskStatus.RUNNING
        task.updated_at = datetime.now(timezone.utc)
        self.storage.save_task(task)

        max_pages = request.max_pages or self.settings.max_pages_per_task
        max_nav_steps = self.settings.max_nav_steps

        try:
            if not self.settings.is_gemini_configured:
                raise RuntimeError(
                    "GEMINI_API_KEY is not configured in backend/.env. Add a valid key and restart the backend."
                )

            # 1. Request understanding
            self._emit_progress(task_id, "planning", "Analyzing your question and identifying required facts...")
            plan = await self.planner.plan(task.question, provided_urls=task.urls)
            self._emit_progress(
                task_id,
                "planning",
                f"Plan ready: targeting {len(plan.target_facts)} fact(s). {plan.intent_summary}",
                status="success",
            )

            # 2. URL selection or automatic web search
            candidate_urls: list[str] = []
            seen_candidates: set[str] = set()
            sources: list[SourceSummary] = []

            for raw_url in task.urls:
                ok, reason = validate_public_url(raw_url, resolve_dns=False)
                if not ok:
                    sources.append(SourceSummary(title=raw_url, url=raw_url, status="invalid", error=reason))
                    self._emit_progress(task_id, "urls", f"Skipped invalid URL {raw_url}: {reason}", status="warning")
                    continue
                norm = normalize_url(raw_url)
                if norm not in seen_candidates:
                    seen_candidates.add(norm)
                    candidate_urls.append(raw_url)

            if not candidate_urls:
                self._emit_progress(task_id, "search", "Searching the web for relevant sources...")
                for query in plan.search_queries:
                    self._emit_progress(task_id, "search", f"Running search query: '{query}'")
                    try:
                        hits = await self.search_provider.search(query, limit=self.settings.search_results_limit)
                        for hit in hits:
                            norm = normalize_url(hit.url)
                            if norm not in seen_candidates:
                                seen_candidates.add(norm)
                                candidate_urls.append(hit.url)
                    except Exception as exc:
                        self._emit_progress(
                            task_id,
                            "search",
                            f"Search query failed ({query}): {exc}",
                            status="warning",
                        )

            if not candidate_urls:
                raise RuntimeError("No valid public URLs could be discovered or supplied for this research task.")

            self._emit_progress(
                task_id,
                "search",
                f"Prepared {min(len(candidate_urls), max_pages)} initial URL(s) for browser inspection.",
                status="success",
            )

            # 3. Playwright browser navigation & content extraction
            visited_norm: set[str] = set()
            visited_pages: list[PageContent] = []
            queue_urls = list(candidate_urls)
            nav_steps = 0

            async with self.browser_factory(
                self.settings.page_timeout_ms, max_pages, max_nav_steps
            ) as browser:
                while queue_urls and len(visited_pages) < max_pages and nav_steps < max_nav_steps:
                    target_url = queue_urls.pop(0)
                    norm = normalize_url(target_url)
                    if norm in visited_norm:
                        continue

                    visited_norm.add(norm)
                    nav_steps += 1
                    self._emit_progress(
                        task_id,
                        "browsing",
                        f"Opening page ({nav_steps}/{max_nav_steps}): {target_url}",
                    )
                    page = await browser.fetch_page(target_url)
                    visited_norm.add(normalize_url(page.final_url))

                    if page.success:
                        visited_pages.append(page)
                        sources.append(SourceSummary(title=page.title, url=page.final_url, status="visited"))
                        self._emit_progress(
                            task_id,
                            "browsing",
                            f"Loaded '{page.title}' ({len(page.text)} chars extracted).",
                            status="success",
                        )

                        # Follow up to 1-2 relevant sub-links if we have budget and user didn't lock to exact pages
                        remaining_slots = max_pages - len(visited_pages)
                        if remaining_slots > 0 and page.links and len(queue_urls) < remaining_slots:
                            followups = await self.planner.select_followup_links(
                                question=task.question,
                                target_facts=plan.target_facts,
                                candidate_links=page.links,
                                visited_urls=visited_norm | {normalize_url(u) for u in queue_urls},
                                max_follow=min(2, remaining_slots),
                            )
                            for f_url in followups:
                                queue_urls.append(f_url)
                                self._emit_progress(
                                    task_id,
                                    "browsing",
                                    f"Queued relevant follow-up link: {f_url}",
                                )
                    else:
                        status_label = "blocked" if page.blocked_reason else "failed"
                        sources.append(
                            SourceSummary(
                                title=page.title or target_url,
                                url=page.final_url,
                                status=status_label,
                                error=page.error,
                            )
                        )
                        self._emit_progress(
                            task_id,
                            "browsing",
                            f"Could not read {target_url}: {page.error}",
                            status="warning",
                        )

            # 4. Gemini fact extraction
            all_evidence: list[EvidenceItem] = []
            missing_notes: list[str] = []

            for page in visited_pages:
                self._emit_progress(task_id, "extracting", f"Extracting facts from '{page.title}'...")
                try:
                    extracted, missing_note = await self.extractor.extract_from_page(
                        question=task.question,
                        target_facts=plan.target_facts,
                        page=page,
                    )
                    all_evidence.extend(extracted)
                    if missing_note:
                        missing_notes.append(f"{page.title}: {missing_note}")
                except Exception as exc:
                    self._emit_progress(
                        task_id,
                        "extracting",
                        f"Extraction failed for {page.final_url}: {exc}",
                        status="warning",
                    )

            # 5. Evidence verification
            self._emit_progress(
                task_id,
                "verifying",
                f"Verifying {len(all_evidence)} extracted fact(s) against webpage text...",
            )
            verified_evidence = self.verifier.verify_quotes(all_evidence, visited_pages)
            verified_evidence, conflicts = await self.verifier.audit_with_gemini(task.question, verified_evidence)

            verified_count = sum(1 for item in verified_evidence if item.verified)
            self._emit_progress(
                task_id,
                "verifying",
                f"Verification complete: {verified_count}/{len(verified_evidence)} fact(s) confirmed verbatim.",
                status="success" if verified_count > 0 else "warning",
            )

            # 6. Final answer generation
            self._emit_progress(task_id, "answering", "Generating evidence-based answer with citations...")
            answer_md, warnings = await self.answer_generator.generate(
                question=task.question,
                evidence=verified_evidence,
                sources=sources,
                conflicts=conflicts,
                missing_notes=missing_notes,
            )

            task.answer = answer_md
            task.unverified_warnings = warnings
            task.conflicts = conflicts
            task.evidence = verified_evidence
            task.sources = sources
            task.status = TaskStatus.COMPLETED
            task.updated_at = datetime.now(timezone.utc)
            self._emit_progress(task_id, "completed", "Research completed.", status="success")
            self._notify_subscribers(task_id, {"type": "done", "task": task.model_dump(mode="json")})

        except Exception as exc:
            err_msg = str(exc).strip() or type(exc).__name__
            task.status = TaskStatus.FAILED
            task.error = err_msg
            task.updated_at = datetime.now(timezone.utc)
            self._emit_progress(task_id, "failed", f"Research failed: {err_msg}", status="error")
            self._notify_subscribers(task_id, {"type": "done", "task": task.model_dump(mode="json")})
