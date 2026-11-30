import asyncio

from app.agent.knowledge_graph import (
    ExtractedEntity,
    KnowledgeGraphBuilder,
    LLMEntityExtractionOutput,
)
from app.config import Settings
from app.schemas.research import (
    AnalyzedSourceRef,
    ClaimAnalysisItem,
    ClaimClassification,
    EvidenceAnalysisResult,
    EvidenceAnalysisSummary,
    EvidenceItem,
    GraphNodeType,
)
from app.services.gemini_client import GeminiClient


def _make_gemini(handler):
    settings = Settings(gemini_api_key="dummy-key", _env_file=None)
    gemini = GeminiClient(settings=settings)
    gemini.agenerate_json = handler
    return gemini


def test_knowledge_graph_connects_sources_facts_claims_and_grounded_entities():
    async def fake_entities(prompt, schema_cls, system_instruction=None, temperature=0.0):
        return LLMEntityExtractionOutput(
            entities=[
                ExtractedEntity(
                    label="Python Software Foundation",
                    entity_type=GraphNodeType.ORGANIZATION,
                    evidence_indices=[0],
                    relation="mentions",
                ),
                ExtractedEntity(
                    label="Guido van Rossum",
                    entity_type=GraphNodeType.PERSON,
                    evidence_indices=[1],
                    relation="mentions",
                ),
                ExtractedEntity(
                    label="2026",
                    entity_type=GraphNodeType.DATE,
                    evidence_indices=[0],
                    relation="dated_on",
                ),
                # Fabricated entity not present in verified text -> must be rejected
                ExtractedEntity(
                    label="Invented Corp",
                    entity_type=GraphNodeType.ORGANIZATION,
                    evidence_indices=[0],
                    relation="mentions",
                ),
            ]
        )

    evidence = [
        EvidenceItem(
            evidence_id="ev-1",
            fact="Python Software Foundation published the 2026 roadmap.",
            page_title="Python.org",
            source_url="https://www.python.org/",
            quote="Python Software Foundation published the 2026 roadmap.",
            verified=True,
        ),
        EvidenceItem(
            evidence_id="ev-2",
            fact="Python was created by Guido van Rossum.",
            page_title="History Page",
            source_url="https://docs.python.org/history",
            quote="Python was created by Guido van Rossum.",
            verified=True,
        ),
        EvidenceItem(
            evidence_id="ev-3",
            fact="Unverified rumor about Acme Inc.",
            page_title="Rumor Blog",
            source_url="https://rumor.example",
            quote="Unverified quote",
            verified=False,
        ),
    ]

    analysis = EvidenceAnalysisResult(
        summary=EvidenceAnalysisSummary(total_claims=1, contradiction_count=1),
        claims=[
            ClaimAnalysisItem(
                claim="Python governance and history",
                classification=ClaimClassification.CONTRADICTION,
                supporting_sources=[
                    AnalyzedSourceRef(
                        source_title="Python.org",
                        source_url="https://www.python.org/",
                        quote="Python Software Foundation published the 2026 roadmap.",
                        evidence_id="ev-1",
                    )
                ],
                contradicting_sources=[
                    AnalyzedSourceRef(
                        source_title="History Page",
                        source_url="https://docs.python.org/history",
                        quote="Python was created by Guido van Rossum.",
                        evidence_id="ev-2",
                    )
                ],
                explanation="Test relation wiring.",
            )
        ],
    )

    builder = KnowledgeGraphBuilder(_make_gemini(fake_entities))
    kg = asyncio.run(builder.build("Who oversees Python?", evidence, analysis))

    assert kg.failed is False
    labels = {n.label for n in kg.nodes}
    assert "Python Software Foundation" in labels
    assert "Guido van Rossum" in labels
    assert "2026" in labels
    assert "Invented Corp" not in labels
    assert "Unverified rumor about Acme Inc." not in labels

    relations = {e.relation for e in kg.edges}
    assert {"contains_fact", "supports", "contradicts", "mentions", "dated_on"} <= relations


def test_knowledge_graph_graceful_fallback_on_ai_error():
    async def failing_entities(prompt, schema_cls, system_instruction=None, temperature=0.0):
        raise RuntimeError("503 UNAVAILABLE")

    evidence = [
        EvidenceItem(
            evidence_id="ev-1",
            fact="Starter plan costs $10/month.",
            page_title="Pricing",
            source_url="https://example.com/pricing",
            quote="Starter plan costs $10/month.",
            verified=True,
        )
    ]

    builder = KnowledgeGraphBuilder(_make_gemini(failing_entities))
    kg = asyncio.run(builder.build("Price?", evidence, None))
    assert kg.failed is True
    assert kg.node_counts.get("source") == 1
    assert kg.node_counts.get("fact") == 1


def test_knowledge_graph_empty_when_no_verified_evidence():
    builder = KnowledgeGraphBuilder(gemini_client=None)
    kg = asyncio.run(
        builder.build(
            "Test",
            [EvidenceItem(fact="Unverified", page_title="X", source_url="https://x.example", quote="q", verified=False)],
        )
    )
    assert kg.nodes == []
    assert kg.edges == []
