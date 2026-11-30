import asyncio
from app.agent.browser import WebBrowser, extract_readable_content, normalize_url, validate_public_url


def test_validate_public_url():
    ok, _ = validate_public_url("https://example.com/pricing", resolve_dns=False)
    assert ok is True

    for bad in [
        "file:///etc/passwd",
        "javascript:alert(1)",
        "http://localhost:8000",
        "http://127.0.0.1/admin",
        "http://192.168.1.1",
        "http://169.254.169.254/latest/meta-data",
        "not-a-url",
    ]:
        ok, reason = validate_public_url(bad, resolve_dns=False)
        assert ok is False, f"Expected {bad} to be blocked, got ok=True"
        assert reason


def test_normalize_url():
    assert normalize_url("https://Example.COM/pricing/#plan") == "https://example.com/pricing"
    assert normalize_url("https://example.com/") == "https://example.com/"


def test_extract_readable_content():
    html = """
    <html>
      <head><title>  Demo   Pricing  </title><script>var x = 1;</script></head>
      <body>
        <h1>Starter Plan</h1>
        <p>$10 per month billed annually.</p>
        <a href="/features">See Features</a>
        <a href="javascript:void(0)">Ignore JS</a>
      </body>
    </html>
    """
    title, text, links = extract_readable_content(html, "https://example.com/pricing")
    assert title == "Demo Pricing"
    assert "Starter Plan" in text
    assert "$10 per month" in text
    assert "var x = 1" not in text
    assert len(links) == 1
    assert links[0].url == "https://example.com/features"


def test_live_playwright_fetch_example_com():
    async def _run():
        async with WebBrowser(timeout_ms=15000) as browser:
            return await browser.fetch_page("https://example.com")

    result = asyncio.run(_run())
    assert result.success is True, f"Expected success, got error: {result.error}"
    assert "Example Domain" in result.title
    assert "Example Domain" in result.text
    assert len(result.links) >= 1


def test_low_memory_mode_skips_playwright_when_httpx_sufficient(monkeypatch):
    from app.agent.browser import PageContent

    browser = WebBrowser(low_memory_mode=True)
    playwright_started = False

    def fake_start():
        nonlocal playwright_started
        playwright_started = True

    monkeypatch.setattr(browser, "_start_sync", fake_start)
    monkeypatch.setattr(
        browser,
        "_fetch_via_httpx",
        lambda url: PageContent(
            url=url,
            final_url=url,
            title="Pricing",
            text="Starter Plan $10/month. " * 40,
            success=True,
        ),
    )

    result = browser._fetch_page_sync("https://example.com/pricing")
    assert result.success is True
    assert playwright_started is False
