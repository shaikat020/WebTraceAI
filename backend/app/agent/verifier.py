from __future__ import annotations

import re
from typing import Optional
from pydantic import BaseModel, Field

from app.agent.browser import PageContent, normalize_url
from app.schemas.research import EvidenceItem
from app.services.gemini_client import GeminiClient


VERIFIER_SYSTEM_INSTRUCTION = """You are a strict fact-verification auditor.
Given verified source quotes and extracted facts:
1. Check whether each quote truly supports the claimed fact (without exaggeration or mismatch).
2. Identify any conflicts or disagreements across different sources (e.g., differing prices, dates, or claims).
Never invent new facts or resolve conflicts by guessing — report conflicts explicitly."""


class FactSupportJudgment(BaseModel):
    index: int
    supported: bool
    reason: str = ""


class AuditResult(BaseModel):
    judgments: list[FactSupportJudgment] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)


def _normalize_for_match(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def quote_matches_page(quote: str, page_text: str) -> tuple[bool, str]:
    """Check whether an extracted quotation actually appears in the fetched webpage text."""
    norm_quote = _normalize_for_match(quote)
    norm_page = _normalize_for_match(page_text)

    if len(norm_quote) < 6:
        return False, "Quotation is too short to verify reliably."

    if norm_quote in norm_page:
        return True, "Exact quotation verified on fetched webpage."

    if norm_quote.lower() in norm_page.lower():
        return True, "Quotation verified on fetched webpage (case-normalized)."

    # Check sentence/fragment match when quote uses '...' ellipsis
    parts = [p.strip() for p in re.split(r"\.\.\.|…", norm_quote) if len(p.strip()) >= 8]
    if len(parts) >= 2 and all(part.lower() in norm_page.lower() for part in parts):
        return True, "Segmented quotation verified on fetched webpage."

    return False, "Quoted text could not be confirmed verbatim in the fetched webpage."


def extract_context_excerpt(quote: str, page_text: str, radius: int = 220) -> str:
    """Return the surrounding webpage paragraph snippet around a verified quotation."""
    norm_quote = _normalize_for_match(quote)
    norm_page = _normalize_for_match(page_text)
    if not norm_quote or not norm_page:
        return ""

    idx = norm_page.find(norm_quote)
    match_len = len(norm_quote)

    if idx == -1:
        idx = norm_page.lower().find(norm_quote.lower())

    if idx == -1:
        parts = [p.strip() for p in re.split(r"\.\.\.|…", norm_quote) if len(p.strip()) >= 8]
        if parts:
            idx = norm_page.lower().find(parts[0].lower())
            match_len = len(parts[0])

    if idx == -1:
        return ""

    start = max(0, idx - radius)
    end = min(len(norm_page), idx + match_len + radius)
    snippet = norm_page[start:end]
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(norm_page) else ""
    return f"{prefix}{snippet}{suffix}"


class EvidenceVerifier:
    """Verifies extracted facts and quotations against actual Playwright page content."""

    def __init__(self, gemini_client: Optional[GeminiClient] = None):
        self.gemini = gemini_client

    def verify_quotes(
        self,
        items: list[EvidenceItem],
        pages: list[PageContent],
    ) -> list[EvidenceItem]:
        """Verify each EvidenceItem's URL and verbatim quote against collected PageContent."""
        page_by_url: dict[str, PageContent] = {}
        for page in pages:
            if page.success:
                page_by_url[normalize_url(page.final_url)] = page
                page_by_url[normalize_url(page.url)] = page

        verified_items: list[EvidenceItem] = []
        for item in items:
            page = page_by_url.get(normalize_url(item.source_url))
            if page is None:
                verified_items.append(
                    item.model_copy(
                        update={
                            "verified": False,
                            "verification_note": "Source URL was not successfully fetched in this session.",
                        }
                    )
                )
                continue

            matched, note = quote_matches_page(item.quote, page.text)
            excerpt = extract_context_excerpt(item.quote, page.text) if matched else ""
            verified_items.append(
                item.model_copy(
                    update={
                        "page_title": page.title or item.page_title,
                        "source_url": page.final_url,
                        "verified": matched,
                        "verification_note": note,
                        "context_excerpt": excerpt,
                    }
                )
            )
        return verified_items

    async def audit_with_gemini(
        self,
        question: str,
        items: list[EvidenceItem],
    ) -> tuple[list[EvidenceItem], list[str]]:
        """Check fact-to-quote entailment and detect cross-source conflicts using Gemini."""
        if not self.gemini or not items:
            return items, []

        lines: list[str] = []
        for idx, item in enumerate(items):
            lines.append(
                f"[{idx}] VerifiedQuote={item.verified} | Source={item.source_url} | "
                f"Fact={item.fact} | Quote=\"{item.quote}\""
            )

        prompt = (
            f"Question: {question}\n\n"
            "Evidence items:\n"
            + "\n".join(lines)
            + "\n\nCheck whether each quote genuinely supports its fact, and list any factual conflicts across sources."
        )

        try:
            audit = await self.gemini.agenerate_json(
                prompt=prompt,
                schema_cls=AuditResult,
                system_instruction=VERIFIER_SYSTEM_INSTRUCTION,
                temperature=0.0,
            )
        except Exception:
            return items, []

        judgment_map = {j.index: j for j in audit.judgments}
        updated: list[EvidenceItem] = []
        for idx, item in enumerate(items):
            judgment = judgment_map.get(idx)
            if item.verified and judgment is not None and not judgment.supported:
                updated.append(
                    item.model_copy(
                        update={
                            "verified": False,
                            "verification_note": f"Quote matched page, but claim mismatch flagged: {judgment.reason}",
                        }
                    )
                )
            else:
                updated.append(item)

        conflicts = [c.strip() for c in audit.conflicts if c.strip()]
        return updated, conflicts
