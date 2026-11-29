import asyncio
from types import SimpleNamespace

from app.agent.browser import PageLink
from app.agent.planner import ResearchPlan, ResearchPlanner, SelectedLinks
from app.agent.search import DuckDuckGoHTMLSearchProvider, parse_duckduckgo_html
from app.config import Settings
from app.services.gemini_client import GeminiClient


def test_parse_duckduckgo_html():
    sample_html = """
    <html><body>
      <div class="result results_links">
        <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fpricing">Example Pricing</a>
        <a class="result__snippet">Compare annual plans starting at $5/mo.</a>
      </div>
      <div class="result results_links">
        <a class="result__a" href="http://127.0.0.1/secret">Localhost should be filtered</a>
      </div>
    </body></html>
    """
    results = parse_duckduckgo_html(sample_html, limit=5)
    assert len(results) == 1
    assert results[0].url == "https://example.com/pricing"
    assert results[0].title == "Example Pricing"
    assert "$5/mo" in results[0].snippet


def test_planner_with_mock_gemini():
    settings = Settings(gemini_api_key="dummy-key", _env_file=None)
    gemini = GeminiClient(settings=settings)

    async def fake_agenerate_json(prompt, schema_cls, system_instruction=None, temperature=0.1):
        if schema_cls is ResearchPlan:
            return ResearchPlan(
                intent_summary="Compare annual prices of 3 hosting providers",
                requires_multiple_sources=True,
                requires_comparison=True,
                target_facts=["Provider name", "Annual subscription price"],
                search_queries=["hosting providers annual pricing comparison"],
            )
        if schema_cls is SelectedLinks:
            return SelectedLinks(urls=["https://example.com/pricing", "https://evil.invalid/not-in-list"])
        raise AssertionError("Unexpected schema")

    gemini.agenerate_json = fake_agenerate_json
    planner = ResearchPlanner(gemini)

    plan = asyncio.run(planner.plan("Compare annual prices of three hosting providers"))
    assert plan.requires_comparison is True
    assert len(plan.search_queries) == 1

    chosen = asyncio.run(
        planner.select_followup_links(
            question="Compare prices",
            target_facts=["Price"],
            candidate_links=[
                PageLink(text="Pricing", url="https://example.com/pricing"),
                PageLink(text="About", url="https://example.com/about"),
            ],
            visited_urls=set(),
        )
    )
    assert chosen == ["https://example.com/pricing"]


def test_live_duckduckgo_search():
    provider = DuckDuckGoHTMLSearchProvider(timeout_seconds=15.0)
    results = asyncio.run(provider.search("Python official website", limit=3))
    assert len(results) >= 1
    assert any("python.org" in r.url.lower() for r in results)
