from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.research import EvidenceItem, SourceSummary
from app.services.gemini_client import GeminiClient


ANSWER_SYSTEM_INSTRUCTION = """You are WebTrace AI, an evidence-grounded research assistant.
STRICT GROUNDING RULES:
1. Base your answer ONLY on the verified evidence items provided below.
2. Never invent facts, prices, specifications, quotations, or URLs.
3. Give a direct answer first, followed by relevant details and a clean markdown comparison table or bullet points when comparison is requested.
4. Cite sources inline as clickable markdown links: [Source Title](source_url), using ONLY URLs present in the evidence list.
5. If requested information is missing from the collected evidence, state clearly that it could not be found.
6. If conflicts exist across sources, explicitly present both conflicting claims instead of silently choosing one.
7. Clearly warn the user about any unverified claims or unavailable/blocked sources."""


class GeneratedAnswerOutput(BaseModel):
    answer_markdown: str = Field(..., description="Clear, well-structured markdown answer with inline source links.")
    unverified_warnings: list[str] = Field(
        default_factory=list,
        description="Warnings about unverified claims, missing facts, or blocked sources.",
    )


class AnswerGenerator:
    """Synthesizes an evidence-grounded final answer using Gemini."""

    def __init__(self, gemini_client: GeminiClient):
        self.gemini = gemini_client

    async def generate(
        self,
        question: str,
        evidence: list[EvidenceItem],
        sources: list[SourceSummary],
        conflicts: list[str],
        missing_notes: list[str],
    ) -> tuple[str, list[str]]:
        verified = [item for item in evidence if item.verified]
        unverified = [item for item in evidence if not item.verified]

        if not verified:
            failed_details = [
                f"- {s.url}: {s.error}" for s in sources if s.status != "visited" and s.error
            ]
            warnings = [
                "No facts could be verified verbatim against the visited webpages.",
            ]
            if unverified:
                warnings.append(
                    f"{len(unverified)} extracted claim(s) failed quote verification and were excluded from verified facts."
                )
            answer_lines = [
                "I could not find verified evidence on the visited webpages to reliably answer your question.",
            ]
            if missing_notes:
                answer_lines.append("\n**Notes from visited pages:**\n" + "\n".join(f"- {n}" for n in missing_notes[:5]))
            if failed_details:
                answer_lines.append("\n**Unavailable or blocked sources:**\n" + "\n".join(failed_details[:5]))
            return "\n".join(answer_lines), warnings

        verified_block = "\n".join(
            f"- Fact: {item.fact}\n  Source: [{item.page_title}]({item.source_url})\n  Verified Quote: \"{item.quote}\""
            for item in verified
        )
        unverified_block = (
            "\n".join(
                f"- Unverified Claim: {item.fact} | Source: {item.source_url} | Reason: {item.verification_note}"
                for item in unverified
            )
            if unverified
            else "None"
        )
        conflicts_block = "\n".join(f"- {c}" for c in conflicts) if conflicts else "None"
        missing_block = "\n".join(f"- {m}" for m in missing_notes) if missing_notes else "None"
        failed_sources = [f"- {s.url}: {s.error}" for s in sources if s.status != "visited" and s.error]
        failed_block = "\n".join(failed_sources) if failed_sources else "None"

        prompt = (
            f"User Question:\n{question}\n\n"
            f"Verified Evidence:\n{verified_block}\n\n"
            f"Unverified Claims (DO NOT treat as confirmed facts):\n{unverified_block}\n\n"
            f"Detected Source Conflicts:\n{conflicts_block}\n\n"
            f"Missing Information Notes:\n{missing_block}\n\n"
            f"Unavailable/Blocked Sources:\n{failed_block}\n\n"
            "Write a clear, accurate, evidence-only markdown answer."
        )

        result = await self.gemini.agenerate_json(
            prompt=prompt,
            schema_cls=GeneratedAnswerOutput,
            system_instruction=ANSWER_SYSTEM_INSTRUCTION,
            temperature=0.1,
        )

        warnings = [w.strip() for w in result.unverified_warnings if w.strip()]
        if unverified and not any("unverified" in w.lower() for w in warnings):
            warnings.append(
                f"{len(unverified)} extracted item(s) could not be verified verbatim and are flagged in the evidence list."
            )
        return result.answer_markdown.strip(), warnings
