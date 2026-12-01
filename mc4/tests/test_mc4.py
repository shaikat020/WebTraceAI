import json
import sys
from pathlib import Path

MC4_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MC4_DIR / "app"))

import app as mc4_app  # noqa: E402
import daemon as mc4_daemon  # noqa: E402


def test_write_output_exact_schema(tmp_path):
    path = mc4_app.write_output(
        find_id="find_03",
        answer="$20/month",
        source_urls=["https://example.com/pricing"],
        output_dir=tmp_path,
    )
    assert path.name == "find_03_output.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == {
        "answer": "$20/month",
        "source_urls": ["https://example.com/pricing"],
    }


def test_write_output_empty_refusal(tmp_path):
    path = mc4_app.write_output(
        find_id="find_10",
        answer="",
        source_urls=["https://example.com/ignored"],
        output_dir=tmp_path,
    )
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == {"answer": "", "source_urls": []}


def test_crawl_and_process_query_navigates_to_pricing_subpage():
    pages = {
        "http://mocksite.local/": mc4_daemon.parse_html_page(
            "http://mocksite.local/",
            '<html><head><title>Home</title></head><body><a href="/pricing">Pricing Plans</a><p>Welcome</p></body></html>',
        ),
        "http://mocksite.local/pricing": mc4_daemon.parse_html_page(
            "http://mocksite.local/pricing",
            "<html><head><title>Pricing</title></head><body><h1>Pro Plan</h1><p>Pro costs $29/month.</p></body></html>",
        ),
    }

    def fake_fetch(url):
        return pages.get(url)

    def fake_llm(system_prompt, user_prompt):
        assert "$29/month" in user_prompt
        return '{"answer": "$29/month", "source_urls": ["http://mocksite.local/pricing"]}'

    result = mc4_daemon.process_query(
        description="What is the monthly price of the Pro Plan?",
        url="http://mocksite.local/",
        llm_fn=fake_llm,
        fetch_fn=fake_fetch,
    )
    assert result == {
        "answer": "$29/month",
        "source_urls": ["http://mocksite.local/pricing"],
    }


def test_process_query_normalizes_refusal_and_filters_unvisited_urls():
    pages = {
        "http://mocksite.local/": mc4_daemon.parse_html_page(
            "http://mocksite.local/",
            "<html><body><p>Nothing relevant here.</p></body></html>",
        ),
    }

    result = mc4_daemon.process_query(
        description="What is the CEO's phone number?",
        url="http://mocksite.local/",
        llm_fn=lambda s, u: '{"answer": "I could not find that on the page.", "source_urls": ["http://fake.url"]}',
        fetch_fn=lambda url: pages.get(url),
    )
    assert result == {"answer": "", "source_urls": []}
