import asyncio

from app.agent.browser import PageContent, extract_page_metadata
from app.agent.source_quality import (
    LLMSourceClass,
    LLMSourceQualityOutput,
    SourceQualityAnalyzer,
)
from app.agent.timeline_extractor import (
    LLMDateEvent,
    LLMTimelineOutput,
    TimelineExtractor,
)
from app.config import Settings
from app.schemas.research import (
    AnalyzedSourceRef,
    ClaimAnalysisItem,
    ClaimClassification,
    EvidenceAnalysisResult,
    EvidenceAnalysisSummary,
    EvidenceItem,
    SourceSummary,
)
from app.services.gemini_client import GeminiClient


def _make_gemini(handler):
    settings = Settings(gemini_api_key="dummy-key", _env_file=None)
    gemini = GeminiClient(settings=settings)
    gemini.agenerate_json = handler
    return gemini


def test_extract_page_metadata():
    html = """
    <html>
      <head>
        <meta name="author" content="Jane Doe" />
        <meta property="article:published_time" content="2026-05-12" />
      </head>
      <body><p>Hello</p></body>
    </html>
    """
    author, pub_date = extract_page_metadata(html)
    assert author == "Jane Doe"
    assert pub_date == "2026-05-12"


def test_source_quality_analyzer():
    async def fake_json(prompt, schema_cls, system_instruction=None, temperature=0.0):
        return LLMSourceQualityOutput(
            classifications=[
                LLMSourceClass(index=0, source_type="primary_official", is_primary_source=True, note="Official pricing page."),
                LLMSourceClass(index=1, source_type="community_forum", is_primary_source=False, note="Forum discussion."),
            ]
        )

    sources = [
        SourceSummary(title="Vendor Pricing", url="https://vendor.example/pricing", status="visited", author="Vendor Team", published_date="2026-01-10"),
        SourceSummary(title="Community Thread", url="https://forum.example/thread", status="visited"),
    ]
    pages = [
        PageContent(url="https://vendor.example/pricing", final_url="https://vendor.example/pricing", title="Vendor Pricing", text="Plan is $20/mo", success=True),
        PageContent(url="https://forum.example/thread", final_url="https://forum.example/thread", title="Community Thread", text="I think it is $20/mo", success=True),
    ]
    evidence = [
        EvidenceItem(evidence_id="ev-1", fact="Plan is $20/mo.", page_title="Vendor Pricing", source_url="https://vendor.example/pricing", quote="Plan is $20/mo", verified=True),
        EvidenceItem(evidence_id="ev-2", fact="User says $20/mo.", page_title="Community Thread", source_url="https://forum.example/thread", quote="I think it is $20/mo", verified=True),
    ]
    analysis = EvidenceAnalysisResult(
        summary=EvidenceAnalysisSummary(total_claims=1, agreement_count=1),
        claims=[
            ClaimAnalysisItem(
                claim="Plan is $20/mo",
                classification=ClaimClassification.AGREEMENT,
                supporting_sources=[
                    AnalyzedSourceRef(source_title="Vendor Pricing", source_url="https://vendor.example/pricing", quote="Plan is $20/mo", evidence_id="ev-1"),
                    AnalyzedSourceRef(source_title="Community Thread", source_url="https://forum.example/thread", quote="I think it is $20/mo", evidence_id="ev-2"),
                ],
                explanation="Agree on $20/mo",
            )
        ],
    )

    analyzer = SourceQualityAnalyzer(_make_gemini(fake_json))
    quality = asyncio.run(analyzer.evaluate("Price?", sources, pages, evidence, analysis))
    assert len(quality) == 2
    assert quality[0].quality_tier == "high"
    assert quality[0].is_primary_source is True
    assert quality[0].author == "Vendor Team"
    assert quality[1].author == "Not stated"
    assert quality[1].corroboration_count == 1


def test_timeline_extractor_sorts_and_rejects_invented_dates():
    async def fake_json(prompt, schema_cls, system_instruction=None, temperature=0.0):
        return LLMTimelineOutput(
            events=[
                LLMDateEvent(date_label="2025", sort_key="2025-01-01", event="Version 2.0 released.", evidence_index=1),
                LLMDateEvent(date_label="2023", sort_key="2023-01-01", event="Company founded.", evidence_index=0),
                # Invented date not in evidence text -> rejected
                LLMDateEvent(date_label="1999", sort_key="1999-01-01", event="Invented event.", evidence_index=0),
            ]
        )

    evidence = [
        EvidenceItem(evidence_id="ev-1", fact="Founded in 2023.", page_title="About", source_url="https://a.example/about", quote="Company founded in 2023.", verified=True),
        EvidenceItem(evidence_id="ev-2", fact="Released v2 in 2025.", page_title="Blog", source_url="https://a.example/blog", quote="Version 2.0 released in 2025.", verified=True),
    ]

    extractor = TimelineExtractor(_make_gemini(fake_json))
    timeline = asyncio.run(extractor.extract("Company history", evidence))
    assert timeline.failed is False
    assert len(timeline.events) == 2
    assert timeline.events[0].date_label == "2023"
    assert timeline.events[1].date_label == "2025"
