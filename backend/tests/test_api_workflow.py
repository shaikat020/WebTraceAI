import time
from fastapi.testclient import TestClient

from app.agent.answer_generator import GeneratedAnswerOutput
from app.agent.browser import PageContent
from app.agent.conflict_analyzer import LLMClaimGroup, LLMConflictAnalysisOutput
from app.agent.extractor import ExtractedFactCandidate, PageExtractionOutput
from app.agent.knowledge_graph import ExtractedEntity, LLMEntityExtractionOutput
from app.agent.planner import ResearchPlan, SelectedLinks
from app.agent.search import SearchResult
from app.agent.source_quality import LLMSourceClass, LLMSourceQualityOutput
from app.agent.timeline_extractor import LLMDateEvent, LLMTimelineOutput
from app.agent.verifier import AuditResult, FactSupportJudgment
from app.config import Settings
from app.main import create_app
from app.schemas.research import ClaimClassification, GraphNodeType
from app.services.auth import AuthService
from app.services.gemini_client import GeminiClient
from app.services.orchestrator import LLMFollowUpOutput, ResearchOrchestrator
from app.services.storage import ResearchStorage


class FakeSearchProvider:
    name = "fake"

    async def search(self, query: str, limit: int = 5):
        return [
            SearchResult(
                title="HostOne Pricing",
                url="https://hostone.example/pricing",
                snippet="Annual plan $60/year",
                provider="fake",
            ),
            SearchResult(
                title="HostTwo Pricing",
                url="https://hosttwo.example/pricing",
                snippet="Annual plan $48/year",
                provider="fake",
            ),
        ]


class FakeBrowser:
    def __init__(self, timeout_ms: int, max_pages: int, max_nav_steps: int):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    async def fetch_page(self, url: str) -> PageContent:
        if "hostone.example" in url:
            return PageContent(
                url=url,
                final_url="https://hostone.example/pricing",
                title="HostOne Pricing",
                text="HostOne Starter Plan costs $60 per year with 1 website.",
                success=True,
            )
        return PageContent(
            url=url,
            final_url="https://hosttwo.example/pricing",
            title="HostTwo Pricing",
            text="HostTwo Basic Plan is $48 per year billed annually.",
            success=True,
        )


def test_end_to_end_api_research_pipeline(tmp_path):
    settings = Settings(
        gemini_api_key="dummy-test-key",
        database_path=str(tmp_path / "test_webtrace.db"),
        _env_file=None,
    )
    gemini = GeminiClient(settings=settings)

    async def fake_agenerate_json(prompt, schema_cls, system_instruction=None, temperature=0.1):
        if schema_cls is ResearchPlan:
            return ResearchPlan(
                intent_summary="Compare annual prices",
                requires_multiple_sources=True,
                requires_comparison=True,
                target_facts=["Annual price"],
                search_queries=["host pricing annual"],
            )
        if schema_cls is SelectedLinks:
            return SelectedLinks(urls=[])
        if schema_cls is PageExtractionOutput:
            if "hostone.example" in prompt:
                return PageExtractionOutput(
                    facts=[
                        ExtractedFactCandidate(
                            fact="HostOne Starter Plan costs $60/year.",
                            quote="HostOne Starter Plan costs $60 per year",
                        )
                    ]
                )
            return PageExtractionOutput(
                facts=[
                    ExtractedFactCandidate(
                        fact="HostTwo Basic Plan costs $48/year.",
                        quote="HostTwo Basic Plan is $48 per year billed annually.",
                    )
                ]
            )
        if schema_cls is AuditResult:
            return AuditResult(
                judgments=[
                    FactSupportJudgment(index=0, supported=True, reason="Matches"),
                    FactSupportJudgment(index=1, supported=True, reason="Matches"),
                ],
                conflicts=[],
            )
        if schema_cls is LLMConflictAnalysisOutput:
            return LLMConflictAnalysisOutput(
                claims=[
                    LLMClaimGroup(
                        claim="HostOne Starter costs $60/year",
                        classification=ClaimClassification.UNIQUE,
                        supporting_indices=[0],
                        explanation="Reported only on HostOne pricing page.",
                    ),
                    LLMClaimGroup(
                        claim="HostTwo Basic costs $48/year",
                        classification=ClaimClassification.UNIQUE,
                        supporting_indices=[1],
                        explanation="Reported only on HostTwo pricing page.",
                    ),
                ]
            )
        if schema_cls is LLMEntityExtractionOutput:
            return LLMEntityExtractionOutput(
                entities=[
                    ExtractedEntity(
                        label="HostOne",
                        entity_type=GraphNodeType.ORGANIZATION,
                        evidence_indices=[0],
                    ),
                    ExtractedEntity(
                        label="HostTwo",
                        entity_type=GraphNodeType.ORGANIZATION,
                        evidence_indices=[1],
                    ),
                ]
            )
        if schema_cls is LLMSourceQualityOutput:
            return LLMSourceQualityOutput(
                classifications=[
                    LLMSourceClass(index=0, source_type="primary_official", is_primary_source=True, note="Official pricing"),
                    LLMSourceClass(index=1, source_type="primary_official", is_primary_source=True, note="Official pricing"),
                ]
            )
        if schema_cls is LLMTimelineOutput:
            return LLMTimelineOutput(events=[])
        if schema_cls is LLMFollowUpOutput:
            return LLMFollowUpOutput(
                answer="HostTwo is $48/year, which is $12 cheaper per year than HostOne ($60/year).",
                cited_evidence_ids=["ev-1", "ev-2"],
            )
        if schema_cls is GeneratedAnswerOutput:
            return GeneratedAnswerOutput(
                answer_markdown=(
                    "**HostTwo** is cheaper at **$48/year** compared to **HostOne** at **$60/year**.\n\n"
                    "- [HostOne Pricing](https://hostone.example/pricing)\n"
                    "- [HostTwo Pricing](https://hosttwo.example/pricing)"
                ),
                unverified_warnings=[],
            )
        raise AssertionError(f"Unexpected schema {schema_cls}")

    gemini.agenerate_json = fake_agenerate_json

    app = create_app()
    with TestClient(app) as client:
        storage = ResearchStorage(tmp_path / "test_webtrace.db")
        app.state.storage = storage
        app.state.auth_service = AuthService(storage=storage, settings=settings)
        app.state.orchestrator = ResearchOrchestrator(
            settings=settings,
            storage=storage,
            gemini_client=gemini,
            search_provider=FakeSearchProvider(),
            browser_factory=FakeBrowser,
        )

        reg = client.post(
            "/api/auth/register",
            json={
                "name": "Alice",
                "email": "alice@example.com",
                "username": "alice_dev",
                "password": "password123",
                "confirm_password": "password123",
            },
        )
        assert reg.status_code == 201
        login = client.post(
            "/api/auth/login",
            json={"email": "alice@example.com", "password": "password123"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create a Research Collection first
        col_resp = client.post(
            "/api/collections",
            json={"name": "Hosting Research", "description": "Pricing comparisons"},
            headers=headers,
        )
        assert col_resp.status_code == 201
        collection_id = col_resp.json()["collection_id"]

        resp = client.post(
            "/api/research",
            json={
                "question": "Compare annual prices of HostOne and HostTwo",
                "collection_id": collection_id,
            },
            headers=headers,
        )
        assert resp.status_code == 202
        task_id = resp.json()["task_id"]

        final_data = None
        for _ in range(30):
            poll = client.get(f"/api/research/{task_id}", headers=headers)
            assert poll.status_code == 200
            data = poll.json()
            if data["status"] in ("completed", "failed"):
                final_data = data
                break
            time.sleep(0.05)

        assert final_data is not None
        assert final_data["status"] == "completed"
        assert "HostTwo" in final_data["answer"]
        assert len(final_data["evidence"]) == 2
        assert all(ev["verified"] is True for ev in final_data["evidence"])
        assert final_data["evidence_analysis"] is not None
        assert final_data["evidence_analysis"]["summary"]["total_claims"] == 2
        assert final_data["evidence_analysis"]["summary"]["unique_count"] == 2
        assert final_data["knowledge_graph"] is not None
        assert final_data["knowledge_graph"]["node_counts"]["organization"] == 2
        assert len(final_data["source_quality"]) == 2
        assert final_data["collection_id"] == collection_id
        assert len(final_data["sources"]) == 2

        # Test Follow-up Research Chat on completed task
        followup_resp = client.post(
            f"/api/research/{task_id}/follow-up",
            json={"question": "How much cheaper is HostTwo per year?"},
            headers=headers,
        )
        assert followup_resp.status_code == 200
        fu_data = followup_resp.json()
        assert len(fu_data["follow_ups"]) == 2
        assert len(fu_data["follow_ups"][1]["citations"]) == 2

        history = client.get("/api/research", headers=headers)
        assert history.status_code == 200
        assert len(history.json()) == 1

        # Second user cannot access Alice's task or analysis
        client.post(
            "/api/auth/register",
            json={
                "name": "Bob",
                "email": "bob@example.com",
                "username": "bob_dev",
                "password": "password456",
                "confirm_password": "password456",
            },
        )
        bob_token = client.post(
            "/api/auth/login",
            json={"email": "bob@example.com", "password": "password456"},
        ).json()["access_token"]
        assert (
            client.get(
                f"/api/research/{task_id}",
                headers={"Authorization": f"Bearer {bob_token}"},
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/api/research/{task_id}/follow-up",
                json={"question": "Try stealing task"},
                headers={"Authorization": f"Bearer {bob_token}"},
            ).status_code
            == 404
        )
        assert len(client.get("/api/collections", headers={"Authorization": f"Bearer {bob_token}"}).json()) == 0

        with client.stream("GET", f"/api/research/{task_id}/events?token={token}") as sse:
            assert sse.status_code == 200
            body = "".join(sse.iter_text())
            assert "event: progress" in body
            assert '"step": "analyzing"' in body
            assert "event: done" in body

        deleted = client.delete(f"/api/research/{task_id}", headers=headers)
        assert deleted.status_code == 204
        assert client.get(f"/api/research/{task_id}", headers=headers).status_code == 404
