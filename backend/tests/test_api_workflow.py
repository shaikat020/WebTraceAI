import time
from fastapi.testclient import TestClient

from app.agent.answer_generator import GeneratedAnswerOutput
from app.agent.browser import PageContent
from app.agent.extractor import ExtractedFactCandidate, PageExtractionOutput
from app.agent.planner import ResearchPlan, SelectedLinks
from app.agent.search import SearchResult
from app.agent.verifier import AuditResult, FactSupportJudgment
from app.config import Settings
from app.main import create_app
from app.services.auth import AuthService
from app.services.gemini_client import GeminiClient
from app.services.orchestrator import ResearchOrchestrator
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

        resp = client.post(
            "/api/research",
            json={"question": "Compare annual prices of HostOne and HostTwo"},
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
        assert len(final_data["sources"]) == 2

        history = client.get("/api/research", headers=headers)
        assert history.status_code == 200
        assert len(history.json()) == 1

        with client.stream("GET", f"/api/research/{task_id}/events?token={token}") as sse:
            assert sse.status_code == 200
            body = "".join(sse.iter_text())
            assert "event: progress" in body
            assert "event: done" in body

        deleted = client.delete(f"/api/research/{task_id}", headers=headers)
        assert deleted.status_code == 204
        assert client.get(f"/api/research/{task_id}", headers=headers).status_code == 404
