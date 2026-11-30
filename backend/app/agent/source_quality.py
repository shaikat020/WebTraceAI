from __future__ import annotations

from typing import Literal, Optional
from urllib.parse import urlparse
from pydantic import BaseModel, Field

from app.agent.browser import PageContent, normalize_url
from app.schemas.research import (
    ClaimClassification,
    EvidenceAnalysisResult,
    EvidenceItem,
    SourceQualityItem,
    SourceSummary,
)
from app.services.gemini_client import GeminiClient


SOURCE_QUALITY_SYSTEM_INSTRUCTION = """You classify web sources used in a research report.
For each source, determine:
- source_type: one of "primary_official", "documentation", "academic_research", "secondary_media", "community_forum", or "other".
- is_primary_source: true ONLY if this is an official vendor/organization site, official docs, or original primary dataset/paper.
- note: one concise sentence explaining the classification without inventing authorship or dates."""


class LLMSourceClass(BaseModel):
    index: int
    source_type: Literal[
        "primary_official",
        "documentation",
        "academic_research",
        "secondary_media",
        "community_forum",
        "other",
    ]
    is_primary_source: bool
    note: str = ""


class LLMSourceQualityOutput(BaseModel):
    classifications: list[LLMSourceClass] = Field(default_factory=list)


def _heuristic_source_type(url: str, title: str) -> tuple[str, bool]:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    path = (parsed.path or "").lower()
    combined = f"{host} {path} {title.lower()}"

    if host.endswith(".gov") or host.endswith(".edu") or "arxiv.org" in host:
        return "academic_research" if ("arxiv" in host or host.endswith(".edu")) else "primary_official", True
    if "docs." in host or "/docs" in path or "documentation" in combined:
        return "documentation", True
    if "/pricing" in path or "official" in combined:
        return "primary_official", True
    if any(forum in host for forum in ("reddit.com", "stackoverflow.com", "stackexchange.com", "quora.com", "news.ycombinator")):
        return "community_forum", False
    if any(sec in host for sec in ("wikipedia.org", "medium.com", "forbes.com", "techcrunch.com")):
        return "secondary_media", False
    return "other", False


class SourceQualityAnalyzer:
    """Evaluates visited sources by authorship, publication date, primary-source status, evidence count, and corroboration."""

    def __init__(self, gemini_client: Optional[GeminiClient] = None):
        self.gemini = gemini_client

    async def evaluate(
        self,
        question: str,
        sources: list[SourceSummary],
        pages: list[PageContent],
        evidence: list[EvidenceItem],
        evidence_analysis: Optional[EvidenceAnalysisResult] = None,
    ) -> list[SourceQualityItem]:
        visited_sources = [s for s in sources if s.status == "visited"]
        if not visited_sources:
            return []

        page_by_norm: dict[str, PageContent] = {}
        for p in pages:
            if p.success:
                page_by_norm[normalize_url(p.final_url)] = p
                page_by_norm[normalize_url(p.url)] = p

        verified_count_by_norm: dict[str, int] = {}
        for ev in evidence:
            if ev.verified:
                norm = normalize_url(ev.source_url)
                verified_count_by_norm[norm] = verified_count_by_norm.get(norm, 0) + 1

        corroboration_by_norm: dict[str, int] = {}
        conflict_by_norm: dict[str, int] = {}
        if evidence_analysis and evidence_analysis.claims:
            for claim in evidence_analysis.claims:
                if claim.classification == ClaimClassification.AGREEMENT:
                    for ref in claim.supporting_sources:
                        norm = normalize_url(ref.source_url)
                        corroboration_by_norm[norm] = corroboration_by_norm.get(norm, 0) + 1
                elif claim.classification == ClaimClassification.CONTRADICTION:
                    for ref in claim.supporting_sources + claim.contradicting_sources:
                        norm = normalize_url(ref.source_url)
                        conflict_by_norm[norm] = conflict_by_norm.get(norm, 0) + 1

        llm_map: dict[int, LLMSourceClass] = {}
        if self.gemini is not None:
            lines = []
            for idx, src in enumerate(visited_sources):
                page = page_by_norm.get(normalize_url(src.url))
                excerpt = (page.text[:350].replace("\n", " ") if page else "")
                lines.append(
                    f"[{idx}] Title={src.title} | URL={src.url} | Author={src.author or 'Not stated'} | "
                    f"Date={src.published_date or 'Not stated'} | Excerpt={excerpt}"
                )
            prompt = (
                f"Research Question: {question}\n\n"
                "Visited Sources:\n" + "\n".join(lines) + "\n\nClassify each source."
            )
            try:
                out = await self.gemini.agenerate_json(
                    prompt=prompt,
                    schema_cls=LLMSourceQualityOutput,
                    system_instruction=SOURCE_QUALITY_SYSTEM_INSTRUCTION,
                    temperature=0.0,
                )
                llm_map = {item.index: item for item in out.classifications}
            except Exception:
                llm_map = {}

        results: list[SourceQualityItem] = []
        for idx, src in enumerate(visited_sources):
            norm = normalize_url(src.url)
            page = page_by_norm.get(norm)
            author = src.author or (page.author if page else None) or "Not stated"
            pub_date = src.published_date or (page.published_date if page else None) or "Not stated"
            ev_count = verified_count_by_norm.get(norm, 0)
            corr_count = corroboration_by_norm.get(norm, 0)
            conf_count = conflict_by_norm.get(norm, 0)

            if idx in llm_map:
                src_type = llm_map[idx].source_type
                is_primary = llm_map[idx].is_primary_source
                llm_note = llm_map[idx].note.strip()
            else:
                src_type, is_primary = _heuristic_source_type(src.url, src.title)
                llm_note = ""

            # Deterministic quality tier grounded in observable signals
            if ev_count >= 1 and (is_primary or corr_count >= 1) and conf_count == 0:
                tier: Literal["high", "moderate", "limited"] = "high"
            elif ev_count >= 1:
                tier = "moderate"
            else:
                tier = "limited"

            rationale_parts = [
                f"{ev_count} verified quote(s)",
                "primary/official source" if is_primary else f"{src_type.replace('_', ' ')} source",
            ]
            if corr_count > 0:
                rationale_parts.append(f"corroborated on {corr_count} claim(s)")
            if conf_count > 0:
                rationale_parts.append(f"involved in {conf_count} contradiction(s)")
            if author == "Not stated":
                rationale_parts.append("author not stated")
            if pub_date == "Not stated":
                rationale_parts.append("date not stated")
            if llm_note:
                rationale_parts.append(llm_note)

            results.append(
                SourceQualityItem(
                    source_title=src.title or src.url,
                    source_url=src.url,
                    author=author,
                    published_date=pub_date,
                    source_type=src_type,
                    is_primary_source=is_primary,
                    evidence_count=ev_count,
                    corroboration_count=corr_count,
                    conflict_count=conf_count,
                    quality_tier=tier,
                    rationale="; ".join(rationale_parts),
                )
            )

        return results
