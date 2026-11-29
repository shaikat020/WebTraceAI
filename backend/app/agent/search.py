from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional
from urllib.parse import parse_qs, unquote, urlparse

import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel

from app.agent.browser import normalize_url, validate_public_url


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str = ""
    provider: str = ""


class SearchProvider(ABC):
    """Modular search-provider interface for web discovery."""

    name: str = "base"

    @abstractmethod
    async def search(self, query: str, limit: int = 5) -> list[SearchResult]:
        """Execute a web search and return clean public SearchResult items."""


def _decode_ddg_href(raw_href: str) -> Optional[str]:
    """Extract the real destination URL from DuckDuckGo HTML result links."""
    if not raw_href:
        return None
    href = raw_href.strip()
    if href.startswith("//"):
        href = "https:" + href
    parsed = urlparse(href)
    if "duckduckgo.com" in parsed.netloc and parsed.path.startswith("/l/"):
        qs = parse_qs(parsed.query)
        uddg = qs.get("uddg")
        if uddg and uddg[0]:
            return unquote(uddg[0])
    return href


def parse_duckduckgo_lite(html: str, limit: int = 5) -> list[SearchResult]:
    """Parse DuckDuckGo Lite HTML search page into validated SearchResult objects."""
    soup = BeautifulSoup(html, "html.parser")
    results: list[SearchResult] = []
    seen: set[str] = set()

    for link_el in soup.select("a.result-link"):
        raw_href = link_el.get("href")
        if not raw_href:
            continue

        decoded = _decode_ddg_href(raw_href)
        if not decoded or "duckduckgo.com/y.js" in decoded:
            continue

        ok, _ = validate_public_url(decoded, resolve_dns=False)
        if not ok:
            continue

        norm = normalize_url(decoded)
        if norm in seen:
            continue
        seen.add(norm)

        title = link_el.get_text(" ", strip=True)
        snippet = ""
        row = link_el.find_parent("tr")
        if row is not None:
            next_row = row.find_next_sibling("tr")
            if next_row is not None:
                snippet_el = next_row.select_one(".result-snippet")
                if snippet_el:
                    snippet = snippet_el.get_text(" ", strip=True)

        results.append(
            SearchResult(
                title=title or decoded,
                url=decoded,
                snippet=snippet,
                provider="duckduckgo_lite",
            )
        )
        if len(results) >= limit:
            break

    return results


def parse_duckduckgo_html(html: str, limit: int = 5) -> list[SearchResult]:
    """Parse DuckDuckGo HTML (standard or lite) into validated SearchResult objects."""
    lite_results = parse_duckduckgo_lite(html, limit=limit)
    if lite_results:
        return lite_results

    soup = BeautifulSoup(html, "html.parser")
    results: list[SearchResult] = []
    seen: set[str] = set()

    for block in soup.select(".result, .results_links"):
        link_el = block.select_one("a.result__a")
        if not link_el or not link_el.get("href"):
            continue

        decoded = _decode_ddg_href(link_el["href"])
        if not decoded:
            continue

        # Skip DuckDuckGo ad redirects
        if "duckduckgo.com/y.js" in decoded:
            continue

        ok, _ = validate_public_url(decoded, resolve_dns=False)
        if not ok:
            continue

        norm = normalize_url(decoded)
        if norm in seen:
            continue
        seen.add(norm)

        title = link_el.get_text(" ", strip=True)
        snippet_el = block.select_one(".result__snippet")
        snippet = snippet_el.get_text(" ", strip=True) if snippet_el else ""

        results.append(
            SearchResult(
                title=title or decoded,
                url=decoded,
                snippet=snippet,
                provider="duckduckgo_html",
            )
        )
        if len(results) >= limit:
            break

    return results


class DuckDuckGoHTMLSearchProvider(SearchProvider):
    """Free, key-less web discovery provider via DuckDuckGo Lite endpoint."""

    name = "duckduckgo_lite"
    ENDPOINT = "https://lite.duckduckgo.com/lite/"

    def __init__(self, timeout_seconds: float = 15.0):
        self.timeout_seconds = timeout_seconds

    async def search(self, query: str, limit: int = 5) -> list[SearchResult]:
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Accept-Language": "en-US,en;q=0.9",
        }
        async with httpx.AsyncClient(timeout=self.timeout_seconds, follow_redirects=True) as client:
            response = await client.get(self.ENDPOINT, params={"q": query}, headers=headers)
            response.raise_for_status()
            return parse_duckduckgo_html(response.text, limit=limit)


class WikipediaSearchProvider(SearchProvider):
    """Fallback factual search provider using MediaWiki OpenSearch API."""

    name = "wikipedia"
    ENDPOINT = "https://en.wikipedia.org/w/api.php"

    def __init__(self, timeout_seconds: float = 15.0):
        self.timeout_seconds = timeout_seconds

    async def search(self, query: str, limit: int = 5) -> list[SearchResult]:
        params = {
            "action": "opensearch",
            "search": query,
            "limit": limit,
            "namespace": 0,
            "format": "json",
        }
        headers = {"User-Agent": "WebTraceAI/0.1 (research-agent)"}
        async with httpx.AsyncClient(timeout=self.timeout_seconds, follow_redirects=True) as client:
            response = await client.get(self.ENDPOINT, params=params, headers=headers)
            response.raise_for_status()
            payload = response.json()

        titles = payload[1] if len(payload) > 1 else []
        snippets = payload[2] if len(payload) > 2 else []
        urls = payload[3] if len(payload) > 3 else []

        results: list[SearchResult] = []
        for title, snippet, url in zip(titles, snippets, urls):
            ok, _ = validate_public_url(url, resolve_dns=False)
            if ok:
                results.append(
                    SearchResult(title=title, url=url, snippet=snippet or "", provider=self.name)
                )
        return results


class FallbackSearchProvider(SearchProvider):
    """Tries primary provider first, falling back to secondary if empty or failed."""

    name = "composite"

    def __init__(self, providers: list[SearchProvider]):
        self.providers = providers

    async def search(self, query: str, limit: int = 5) -> list[SearchResult]:
        last_error: Optional[Exception] = None
        for provider in self.providers:
            try:
                results = await provider.search(query, limit=limit)
                if results:
                    return results
            except Exception as exc:
                last_error = exc
        if last_error is not None:
            raise last_error
        return []


def get_search_provider(provider_name: str = "duckduckgo") -> SearchProvider:
    """Factory returning the configured SearchProvider implementation."""
    normalized = provider_name.strip().lower()
    if normalized in {"duckduckgo", "duckduckgo_html", "duckduckgo_lite", "ddg"}:
        return FallbackSearchProvider([DuckDuckGoHTMLSearchProvider(), WikipediaSearchProvider()])
    if normalized == "wikipedia":
        return WikipediaSearchProvider()
    raise ValueError(f"Unsupported search provider: {provider_name}")
