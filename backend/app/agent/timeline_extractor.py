from __future__ import annotations

import re
from typing import Optional
from pydantic import BaseModel, Field

from app.schemas.research import EvidenceItem, TimelineEvent, TimelineResult
from app.services.gemini_client import GeminiClient


TIMELINE_SYSTEM_INSTRUCTION = """You extract chronological dated events strictly from verified evidence items.
RULES:
1. Extract ONLY events that have an explicit date, month/year, or year literally present in the provided verified evidence.
2. Provide `sort_key` formatted as YYYY-MM-DD (using -01-01 or -01 when only year or month+year is known) for chronological sorting.
3. Reference each event ONLY by its integer `evidence_index`.
4. Never invent dates, events, or facts not present in the verified evidence."""


class LLMDateEvent(BaseModel):
    date_label: str = Field(..., description="Exact date or year string as stated in the evidence.")
    sort_key: str = Field(default="9999-99-99", description="ISO-like YYYY-MM-DD key for chronological sorting.")
    event: str = Field(..., description="Concise factual description of the dated event.")
    evidence_index: int


class LLMTimelineOutput(BaseModel):
    events: list[LLMDateEvent] = Field(default_factory=list)


def _date_appears_in_item(date_label: str, item: EvidenceItem) -> bool:
    needle = re.sub(r"\s+", " ", date_label).strip().lower()
    if len(needle) < 2:
        return False
    haystack = re.sub(r"\s+", " ", f"{item.fact} {item.quote}").lower()
    if needle in haystack:
        return True
    # Also allow matching the 4-digit year if date_label is e.g. "October 2024" and text has "Oct 2024"
    years = re.findall(r"\b(19\d{2}|20\d{2})\b", needle)
    return bool(years and all(y in haystack for y in years))


class TimelineExtractor:
    """Extracts a chronological timeline of dated events from verified evidence."""

    def __init__(self, gemini_client: Optional[GeminiClient] = None):
        self.gemini = gemini_client

    async def extract(self, question: str, evidence: list[EvidenceItem]) -> TimelineResult:
        verified_items = [
            item
            for item in evidence
            if item.verified and item.fact.strip() and item.quote.strip() and item.source_url.strip()
        ]
        if not verified_items:
            return TimelineResult(
                events=[],
                note="No verified evidence was available for timeline extraction.",
                failed=False,
            )

        if self.gemini is None:
            return TimelineResult(
                events=[],
                note="AI timeline extractor was unavailable.",
                failed=True,
            )

        lines = [
            f"[{idx}] Source={item.page_title} ({item.source_url}) | Fact={item.fact} | Quote=\"{item.quote}\""
            for idx, item in enumerate(verified_items)
        ]
        prompt = (
            f"Research Question: {question}\n\n"
            "Verified Evidence:\n"
            + "\n".join(lines)
            + "\n\nExtract dated events in chronological order."
        )

        try:
            raw = await self.gemini.agenerate_json(
                prompt=prompt,
                schema_cls=LLMTimelineOutput,
                system_instruction=TIMELINE_SYSTEM_INSTRUCTION,
                temperature=0.0,
            )
        except Exception as exc:
            return TimelineResult(
                events=[],
                note=f"Timeline extraction could not complete ({type(exc).__name__}).",
                failed=True,
            )

        events: list[TimelineEvent] = []
        seen_keys: set[tuple[str, str]] = set()
        for ev in raw.events:
            idx = ev.evidence_index
            if not isinstance(idx, int) or idx < 0 or idx >= len(verified_items):
                continue
            item = verified_items[idx]
            date_label = ev.date_label.strip()
            event_desc = ev.event.strip()
            if not date_label or not event_desc:
                continue
            if not _date_appears_in_item(date_label, item):
                continue

            dedup = (date_label.lower(), event_desc.lower())
            if dedup in seen_keys:
                continue
            seen_keys.add(dedup)

            sort_key = ev.sort_key.strip() or "9999-99-99"
            events.append(
                TimelineEvent(
                    date_label=date_label,
                    sort_key=sort_key,
                    event=event_desc,
                    source_title=item.page_title or item.source_url,
                    source_url=item.source_url,
                    quote=item.quote,
                    evidence_id=item.evidence_id,
                )
            )

        events.sort(key=lambda e: (e.sort_key, e.date_label))
        note = "No explicit dates or chronological events were found in the verified evidence." if not events else ""
        return TimelineResult(events=events, note=note, failed=False)
