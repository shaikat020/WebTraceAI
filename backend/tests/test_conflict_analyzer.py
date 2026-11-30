import asyncio

from app.agent.conflict_analyzer import (
    ConflictAnalyzer,
    LLMClaimGroup,
    LLMConflictAnalysisOutput,
)
from app.config import Settings
from app.schemas.research import ClaimClassification, EvidenceItem
from app.services.gemini_client import GeminiClient


def _make_gemini(handler):
    settings = Settings(gemini_api_key="dummy-key", _env_file=None)
    gemini = GeminiClient(settings=settings)
    gemini.agenerate_json = handler
    return gemini


def test_agreement_between_differently_worded_claims():
    async def fake_json(prompt, schema_cls, system_instruction=None, temperature=0.0):
        return LLMConflictAnalysisOutput(
            claims=[
                LLMClaimGroup(
                    claim="HostOne annual starter price is $60/year.",
                    classification=ClaimClassification.AGREEMENT,
                    supporting_indices=[0, 1],
                    explanation="Both sources report $60/year for the starter tier using different phrasing.",
                )
            ]
        )

    analyzer = ConflictAnalyzer(_make_gemini(fake_json))
    evidence = [
        EvidenceItem(
            evidence_id="ev-1",
            fact="HostOne Starter costs $60 per year.",
            page_title="HostOne Pricing",
            source_url="https://hostone.example/pricing",
            quote="Starter plan: $60 billed annually",
            verified=True,
        ),
        EvidenceItem(
            evidence_id="ev-2",
            fact="HostOne entry plan is $60/yr.",
            page_title="Independent Review",
            source_url="https://review.example/hostone",
            quote="HostOne charges $60 each year for Starter",
            verified=True,
        ),
    ]

    result = asyncio.run(analyzer.analyze("What is HostOne Starter annual price?", evidence))
    assert result.failed is False
    assert result.summary.total_claims == 1
    assert result.summary.agreement_count == 1
    assert result.claims[0].classification == ClaimClassification.AGREEMENT
    assert len(result.claims[0].supporting_sources) == 2
    assert result.claims[0].confidence is None


def test_direct_contradiction_and_unverified_exclusion():
    captured_prompt = {}

    async def fake_json(prompt, schema_cls, system_instruction=None, temperature=0.0):
        captured_prompt["text"] = prompt
        # Indices 0 and 1 are the ONLY two verified items passed in prompt
        return LLMConflictAnalysisOutput(
            claims=[
                LLMClaimGroup(
                    claim="Service X free tier storage limit",
                    classification=ClaimClassification.CONTRADICTION,
                    supporting_indices=[0],
                    contradicting_indices=[1],
                    explanation="Official docs state 10 GB free storage while partner page states 5 GB.",
                    limitations=["Partner page may reflect an older limit."],
                )
            ]
        )

    analyzer = ConflictAnalyzer(_make_gemini(fake_json))
    evidence = [
        EvidenceItem(
            evidence_id="ev-1",
            fact="Service X includes 10 GB free storage.",
            page_title="Service X Docs",
            source_url="https://servicex.example/docs",
            quote="Free tier includes 10 GB storage.",
            verified=True,
        ),
        EvidenceItem(
            evidence_id="ev-2",
            fact="Service X includes 5 GB free storage.",
            page_title="Partner Directory",
            source_url="https://partner.example/servicex",
            quote="Service X offers 5 GB on the free plan.",
            verified=True,
        ),
        EvidenceItem(
            evidence_id="ev-3",
            fact="Service X includes 999 TB free storage.",
            page_title="Fake Blog",
            source_url="https://fake.example/post",
            quote="999 TB fabricated quote",
            verified=False,
        ),
    ]

    result = asyncio.run(analyzer.analyze("How much free storage does Service X offer?", evidence))
    assert "999 TB" not in captured_prompt["text"]
    assert result.summary.contradiction_count == 1
    assert len(result.claims[0].supporting_sources) == 1
    assert len(result.claims[0].contradicting_sources) == 1
    assert result.claims[0].contradicting_sources[0].evidence_id == "ev-2"


def test_unrelated_claims_different_years_and_different_units():
    async def fake_json(prompt, schema_cls, system_instruction=None, temperature=0.0):
        return LLMConflictAnalysisOutput(
            claims=[
                LLMClaimGroup(
                    claim="Company Z 2024 vs 2025 revenue figures",
                    classification=ClaimClassification.UNCERTAIN,
                    related_indices=[0, 1],
                    explanation="Sources report revenue for different fiscal years (2024 vs 2025), so they are not contradictory.",
                    limitations=["Different time periods (2024 vs 2025)."],
                ),
                LLMClaimGroup(
                    claim="Bandwidth quota stated in TB vs GB",
                    classification=ClaimClassification.AGREEMENT,
                    supporting_indices=[2, 3],
                    explanation="1 TB equals 1,000 GB in decimal units; both describe the same allowance.",
                    limitations=["Unit conversion assumption (1 TB = 1,000 GB)."],
                ),
                LLMClaimGroup(
                    claim="Phone support availability",
                    classification=ClaimClassification.UNIQUE,
                    supporting_indices=[4],
                    explanation="Only one source mentions 24/7 phone support.",
                ),
            ]
        )

    analyzer = ConflictAnalyzer(_make_gemini(fake_json))
    evidence = [
        EvidenceItem(evidence_id="ev-1", fact="2024 revenue was $10M.", page_title="2024 Report", source_url="https://a.example/2024", quote="2024 revenue: $10M", verified=True),
        EvidenceItem(evidence_id="ev-2", fact="2025 revenue was $14M.", page_title="2025 Report", source_url="https://a.example/2025", quote="2025 revenue: $14M", verified=True),
        EvidenceItem(evidence_id="ev-3", fact="Bandwidth is 1 TB/mo.", page_title="Pricing", source_url="https://b.example/pricing", quote="1 TB monthly bandwidth", verified=True),
        EvidenceItem(evidence_id="ev-4", fact="Bandwidth is 1000 GB/mo.", page_title="FAQ", source_url="https://c.example/faq", quote="Includes 1,000 GB transfer", verified=True),
        EvidenceItem(evidence_id="ev-5", fact="Includes 24/7 phone support.", page_title="Support", source_url="https://b.example/support", quote="24/7 phone support included", verified=True),
    ]

    result = asyncio.run(analyzer.analyze("Summarize revenue, bandwidth, and support", evidence))
    assert result.summary.total_claims == 3
    assert result.summary.contradiction_count == 0
    assert result.summary.uncertain_count == 1
    assert result.summary.agreement_count == 1
    assert result.summary.unique_count == 1


def test_insufficient_and_malformed_evidence():
    analyzer = ConflictAnalyzer(gemini_client=None)

    # Zero verified items (all unverified or malformed)
    res_empty = asyncio.run(
        analyzer.analyze(
            "Test",
            [
                EvidenceItem(fact="Unverified", page_title="A", source_url="https://a.example", quote="quote", verified=False),
                EvidenceItem(fact="  ", page_title="B", source_url="https://b.example", quote="quote", verified=True),
            ],
        )
    )
    assert res_empty.summary.total_claims == 0
    assert "No verified evidence" in res_empty.analysis_note

    # Single verified item returns deterministic unique classification
    res_one = asyncio.run(
        analyzer.analyze(
            "Test",
            [
                EvidenceItem(
                    evidence_id="ev-1",
                    fact="Plan costs $12/month.",
                    page_title="Site A",
                    source_url="https://a.example",
                    quote="Plan costs $12/month.",
                    verified=True,
                )
            ],
        )
    )
    assert res_one.summary.total_claims == 1
    assert res_one.summary.unique_count == 1
    assert res_one.claims[0].classification == ClaimClassification.UNIQUE


def test_out_of_range_indices_and_single_source_agreement_guard():
    async def fake_json(prompt, schema_cls, system_instruction=None, temperature=0.0):
        return LLMConflictAnalysisOutput(
            claims=[
                # Out-of-range index 99 should be dropped; only 1 source remains -> downgraded from agreement to unique
                LLMClaimGroup(
                    claim="Single source claim falsely marked agreement",
                    classification=ClaimClassification.AGREEMENT,
                    supporting_indices=[0, 99],
                    explanation="Test guard",
                ),
                # Group with only invalid indices should be discarded entirely
                LLMClaimGroup(
                    claim="Hallucinated group",
                    classification=ClaimClassification.CONTRADICTION,
                    supporting_indices=[-1, 42],
                    explanation="Should be discarded",
                ),
            ]
        )

    analyzer = ConflictAnalyzer(_make_gemini(fake_json))
    evidence = [
        EvidenceItem(evidence_id="ev-1", fact="Fact A", page_title="Site A", source_url="https://a.example", quote="Fact A quote", verified=True),
        EvidenceItem(evidence_id="ev-2", fact="Fact B", page_title="Site B", source_url="https://b.example", quote="Fact B quote", verified=True),
    ]
    result = asyncio.run(analyzer.analyze("Test", evidence))
    assert result.summary.total_claims == 1
    assert result.claims[0].classification == ClaimClassification.UNIQUE
    assert len(result.claims[0].supporting_sources) == 1


def test_gemini_api_failure_handled_gracefully():
    async def failing_json(prompt, schema_cls, system_instruction=None, temperature=0.0):
        raise RuntimeError("503 UNAVAILABLE")

    analyzer = ConflictAnalyzer(_make_gemini(failing_json))
    evidence = [
        EvidenceItem(evidence_id="ev-1", fact="Fact A", page_title="Site A", source_url="https://a.example", quote="Quote A", verified=True),
        EvidenceItem(evidence_id="ev-2", fact="Fact B", page_title="Site B", source_url="https://b.example", quote="Quote B", verified=True),
    ]
    result = asyncio.run(analyzer.analyze("Test", evidence))
    assert result.failed is True
    assert result.summary.total_claims == 2
    assert result.summary.uncertain_count == 2
    assert "503 UNAVAILABLE" in result.analysis_note
