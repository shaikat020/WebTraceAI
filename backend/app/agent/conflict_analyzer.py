from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field

from app.agent.browser import normalize_url
from app.schemas.research import (
    AnalyzedSourceRef,
    ClaimAnalysisItem,
    ClaimClassification,
    EvidenceAnalysisResult,
    EvidenceAnalysisSummary,
    EvidenceItem,
)
from app.services.gemini_client import GeminiClient


CONFLICT_ANALYZER_SYSTEM_INSTRUCTION = """You are a rigorous cross-source evidence analyst for WebTrace AI.
Your job is to compare ONLY the provided verified evidence items and classify each distinct normalized claim.

STRICT ANALYSIS RULES:
1. Classify each distinct claim into exactly one of:
   - "agreement": Two or more distinct sources make substantively equivalent claims (even with different wording).
   - "contradiction": Two or more sources make directly incompatible claims about the same subject, scope, time period, and metric.
   - "unique": Supported by only one source, or cannot be meaningfully compared with other claims.
   - "uncertain": Evidence is ambiguous, incomplete, outdated, or uses unclear/incompatible scopes, definitions, or units.
2. Compare actual meaning rather than surface wording.
3. Do NOT falsely mark differences in wording, units, billing intervals, definitions, dates/years, or subjects/scopes as contradictions.
   - Example: 2024 revenue vs 2025 revenue are different time periods -> classify separately or mark "uncertain" with a clear limitation, NOT a contradiction.
   - Example: "$10/month" vs "$120/year" (when equivalent) or different plan tiers -> explain the unit/tier difference in limitations instead of inventing a contradiction.
4. Never conclude a claim is true simply because more sources repeat it.
5. Reference evidence ONLY by the integer indices provided (e.g., 0, 1, 2). Never invent facts, quotes, or URLs.
6. Omit numeric confidence formulas; leave confidence empty/null unless stating a brief qualitative caveat, and always record relevant limitations."""


class LLMClaimGroup(BaseModel):
    claim: str = Field(..., description="Normalized, neutral statement of the claim being evaluated.")
    classification: ClaimClassification
    supporting_indices: list[int] = Field(default_factory=list)
    contradicting_indices: list[int] = Field(default_factory=list)
    related_indices: list[int] = Field(default_factory=list)
    explanation: str = Field(..., description="Concise explanation of why this classification was assigned.")
    limitations: list[str] = Field(default_factory=list)


class LLMConflictAnalysisOutput(BaseModel):
    claims: list[LLMClaimGroup] = Field(default_factory=list)
    analysis_note: str = ""


def _to_source_ref(item: EvidenceItem) -> AnalyzedSourceRef:
    return AnalyzedSourceRef(
        source_title=item.page_title or item.source_url,
        source_url=item.source_url,
        quote=item.quote,
        evidence_id=item.evidence_id,
    )


def _resolve_indices(
    indices: list[int],
    verified_items: list[EvidenceItem],
) -> list[AnalyzedSourceRef]:
    refs: list[AnalyzedSourceRef] = []
    seen: set[int] = set()
    for idx in indices:
        if not isinstance(idx, int) or idx < 0 or idx >= len(verified_items) or idx in seen:
            continue
        seen.add(idx)
        refs.append(_to_source_ref(verified_items[idx]))
    return refs


def _build_summary(claims: list[ClaimAnalysisItem]) -> EvidenceAnalysisSummary:
    return EvidenceAnalysisSummary(
        total_claims=len(claims),
        agreement_count=sum(1 for c in claims if c.classification == ClaimClassification.AGREEMENT),
        contradiction_count=sum(1 for c in claims if c.classification == ClaimClassification.CONTRADICTION),
        unique_count=sum(1 for c in claims if c.classification == ClaimClassification.UNIQUE),
        uncertain_count=sum(1 for c in claims if c.classification == ClaimClassification.UNCERTAIN),
    )


class ConflictAnalyzer:
    """Analyzes verified cross-source evidence for agreement, contradictions, unique claims, and uncertainty."""

    def __init__(self, gemini_client: Optional[GeminiClient] = None):
        self.gemini = gemini_client

    async def analyze(
        self,
        question: str,
        evidence: list[EvidenceItem],
    ) -> EvidenceAnalysisResult:
        # Strictly exclude unverified items from cross-source analysis.
        verified_items = [
            item
            for item in evidence
            if item.verified and item.fact.strip() and item.quote.strip() and item.source_url.strip()
        ]

        if not verified_items:
            return EvidenceAnalysisResult(
                summary=EvidenceAnalysisSummary(),
                claims=[],
                analysis_note="No verified evidence items were available for cross-source analysis.",
                failed=False,
            )

        distinct_sources = {normalize_url(item.source_url) for item in verified_items}
        if len(verified_items) == 1:
            only_item = verified_items[0]
            claim_item = ClaimAnalysisItem(
                claim=only_item.fact.strip(),
                classification=ClaimClassification.UNIQUE,
                supporting_sources=[_to_source_ref(only_item)],
                explanation="Supported by a single verified source; no other verified sources are available to corroborate or contradict it.",
                limitations=["Single-source evidence only; cross-source comparison requires additional verified sources."],
            )
            claims = [claim_item]
            return EvidenceAnalysisResult(
                summary=_build_summary(claims),
                claims=claims,
                analysis_note="Only one verified evidence item was found.",
                failed=False,
            )

        if self.gemini is None:
            return self._fallback_single_source_grouping(
                verified_items,
                note="AI analyzer was unavailable; claims are listed individually without semantic grouping.",
                failed=True,
            )

        lines: list[str] = []
        for idx, item in enumerate(verified_items):
            ev_label = f" ({item.evidence_id})" if item.evidence_id else ""
            lines.append(
                f"[{idx}]{ev_label} | SourceTitle={item.page_title} | SourceURL={item.source_url} | "
                f"Fact={item.fact} | VerifiedQuote=\"{item.quote}\""
            )

        prompt = (
            f"Research Question:\n{question.strip()}\n\n"
            f"Verified Evidence Items ({len(verified_items)} items across {len(distinct_sources)} source(s)):\n"
            + "\n".join(lines)
            + "\n\nAnalyze all verified claims, normalize equivalent claims, detect genuine contradictions vs. "
              "scope/unit/temporal differences, and return structured ClaimGroup entries referencing only valid item indices."
        )

        try:
            raw_output = await self.gemini.agenerate_json(
                prompt=prompt,
                schema_cls=LLMConflictAnalysisOutput,
                system_instruction=CONFLICT_ANALYZER_SYSTEM_INSTRUCTION,
                temperature=0.0,
            )
        except Exception as exc:
            err = str(exc).strip() or type(exc).__name__
            return self._fallback_single_source_grouping(
                verified_items,
                note=f"Cross-source AI analysis could not complete ({err}); verified claims are preserved individually.",
                failed=True,
            )

        claims: list[ClaimAnalysisItem] = []
        for group in raw_output.claims:
            clean_claim = group.claim.strip()
            clean_explanation = group.explanation.strip()
            if not clean_claim or not clean_explanation:
                continue

            supporting = _resolve_indices(group.supporting_indices, verified_items)
            contradicting = _resolve_indices(group.contradicting_indices, verified_items)
            related = _resolve_indices(group.related_indices, verified_items)

            # Discard groups with zero valid verified evidence references to prevent ungrounded claims.
            if not supporting and not contradicting and not related:
                continue

            limitations = [lim.strip() for lim in group.limitations if lim.strip()]
            classification = group.classification

            # Guard: cannot classify as agreement if fewer than 2 distinct sources support it,
            # and cannot classify as contradiction without contradicting evidence.
            distinct_supporting_urls = {normalize_url(s.source_url) for s in supporting}
            distinct_contradicting_urls = {normalize_url(s.source_url) for s in contradicting}
            all_urls_in_group = distinct_supporting_urls | distinct_contradicting_urls

            if classification == ClaimClassification.CONTRADICTION and (
                not contradicting or len(all_urls_in_group) < 1
            ):
                classification = ClaimClassification.UNCERTAIN
                limitations.append(
                    "Downgraded from contradiction to uncertain because no distinct contradicting evidence reference was linked."
                )
            elif classification == ClaimClassification.AGREEMENT and len(distinct_supporting_urls) < 2:
                if len(distinct_supporting_urls) == 1:
                    classification = ClaimClassification.UNIQUE
                    limitations.append(
                        "Only one distinct source URL supports this claim, so it is classified as unique rather than cross-source agreement."
                    )
                else:
                    classification = ClaimClassification.UNCERTAIN

            claims.append(
                ClaimAnalysisItem(
                    claim=clean_claim,
                    classification=classification,
                    supporting_sources=supporting,
                    contradicting_sources=contradicting,
                    related_sources=related,
                    explanation=clean_explanation,
                    confidence=None,
                    limitations=limitations,
                )
            )

        if not claims:
            return self._fallback_single_source_grouping(
                verified_items,
                note="Semantic analysis returned no mappable claim groups; verified evidence is listed individually.",
                failed=False,
            )

        return EvidenceAnalysisResult(
            summary=_build_summary(claims),
            claims=claims,
            analysis_note=raw_output.analysis_note.strip(),
            failed=False,
        )

    @staticmethod
    def _fallback_single_source_grouping(
        verified_items: list[EvidenceItem],
        note: str,
        failed: bool,
    ) -> EvidenceAnalysisResult:
        claims = [
            ClaimAnalysisItem(
                claim=item.fact.strip(),
                classification=ClaimClassification.UNCERTAIN if failed else ClaimClassification.UNIQUE,
                supporting_sources=[_to_source_ref(item)],
                explanation="Listed individually without cross-source semantic grouping.",
                limitations=[note],
            )
            for item in verified_items
        ]
        return EvidenceAnalysisResult(
            summary=_build_summary(claims),
            claims=claims,
            analysis_note=note,
            failed=failed,
        )
