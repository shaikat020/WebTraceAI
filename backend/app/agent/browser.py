from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
import ipaddress
import re
import socket
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urljoin, urlparse, urlunparse

from bs4 import BeautifulSoup
from playwright.sync_api import Browser, Playwright, TimeoutError as PlaywrightTimeoutError, sync_playwright


BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain", "0.0.0.0"}
BLOCKED_INDICATORS = (
    "verify you are human",
    "captcha",
    "cf-turnstile",
    "g-recaptcha",
    "hcaptcha",
    "access denied",
    "enable javascript and cookies to continue",
)


@dataclass
class PageLink:
    text: str
    url: str


@dataclass
class PageContent:
    url: str
    final_url: str
    title: str
    text: str
    links: list[PageLink] = field(default_factory=list)
    success: bool = True
    error: Optional[str] = None
    blocked_reason: Optional[str] = None
    author: Optional[str] = None
    published_date: Optional[str] = None


def normalize_url(url: str) -> str:
    """Normalize a URL by removing fragments and redundant trailing slashes."""
    parsed = urlparse(url.strip())
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), path, parsed.params, parsed.query, ""))


def _is_disallowed_ip(ip_str: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_public_url(url: str, resolve_dns: bool = True) -> tuple[bool, str]:
    """Validate that a URL uses http/https and does not target private or local networks."""
    if not url or not isinstance(url, str):
        return False, "URL is empty."

    cleaned = url.strip()
    parsed = urlparse(cleaned)

    if parsed.scheme.lower() not in {"http", "https"}:
        return False, f"Unsupported URL scheme '{parsed.scheme}'. Only http and https are allowed."

    if not parsed.netloc or not parsed.hostname:
        return False, "URL is missing a valid hostname."

    hostname = parsed.hostname.lower()
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
        return False, f"Navigation to local/internal host '{hostname}' is blocked."

    # Direct IP literal check
    try:
        ipaddress.ip_address(hostname)
        if _is_disallowed_ip(hostname):
            return False, f"Navigation to non-public IP '{hostname}' is blocked."
        return True, ""
    except ValueError:
        pass

    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(hostname, None)
            for item in addr_info:
                ip_addr = item[4][0]
                if _is_disallowed_ip(ip_addr):
                    return False, f"Host '{hostname}' resolves to non-public IP '{ip_addr}'."
        except socket.gaierror:
            return False, f"Could not resolve hostname '{hostname}'."

    return True, ""


def extract_page_metadata(html: str) -> tuple[Optional[str], Optional[str]]:
    """Extract author and publication date from standard HTML meta/time tags if present."""
    soup = BeautifulSoup(html, "html.parser")
    author: Optional[str] = None
    published_date: Optional[str] = None

    for key in ("author", "article:author", "og:article:author", "twitter:creator", "dc.creator"):
        tag = soup.find("meta", attrs={"name": key}) or soup.find("meta", attrs={"property": key})
        if tag and tag.get("content"):
            val = re.sub(r"\s+", " ", tag["content"]).strip()
            if val:
                author = val[:120]
                break

    for key in (
        "article:published_time",
        "og:published_time",
        "publish_date",
        "pubdate",
        "date",
        "dc.date",
        "dcterms.created",
    ):
        tag = soup.find("meta", attrs={"property": key}) or soup.find("meta", attrs={"name": key})
        if tag and tag.get("content"):
            val = re.sub(r"\s+", " ", tag["content"]).strip()
            if val:
                published_date = val[:60]
                break

    if not published_date:
        time_tag = soup.find("time")
        if time_tag:
            val = (time_tag.get("datetime") or time_tag.get_text(" ", strip=True) or "").strip()
            if val:
                published_date = val[:60]

    return author, published_date


def extract_readable_content(html: str, base_url: str, max_chars: int = 25000, max_links: int = 40) -> tuple[str, str, list[PageLink]]:
    """Parse HTML with BeautifulSoup4 to extract page title, readable text, and clean links."""
    soup = BeautifulSoup(html, "html.parser")

    title = ""
    if soup.title and soup.title.string:
        title = re.sub(r"\s+", " ", soup.title.string).strip()

    # Collect links before decomposing navigation/footer elements if needed,
    # while skipping empty/javascript/anchor-only links.
    links: list[PageLink] = []
    seen_urls: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        absolute = urljoin(base_url, href)
        parsed = urlparse(absolute)
        if parsed.scheme.lower() not in {"http", "https"}:
            continue
        norm = normalize_url(absolute)
        if norm in seen_urls:
            continue
        link_text = re.sub(r"\s+", " ", anchor.get_text(" ", strip=True)).strip()
        if not link_text:
            continue
        seen_urls.add(norm)
        links.append(PageLink(text=link_text[:120], url=absolute))
        if len(links) >= max_links:
            break

    # Remove non-content elements
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "canvas"]):
        tag.decompose()

    raw_text = soup.get_text(separator="\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw_text.splitlines()]
    clean_lines = [line for line in lines if line]
    readable_text = "\n".join(clean_lines)

    if len(readable_text) > max_chars:
        readable_text = readable_text[:max_chars]

    return title, readable_text, links


def _detect_access_block(title: str, text: str, status_code: Optional[int]) -> Optional[str]:
    """Detect CAPTCHAs, login walls, or anti-bot blocks without attempting to bypass them."""
    combined = f"{title}\n{text[:2000]}".lower()
    if status_code in {401, 403, 429}:
        return f"HTTP {status_code} access restriction encountered."
    for marker in BLOCKED_INDICATORS:
        if marker in combined and len(text) < 2500:
            return f"Page appears gated by '{marker}'."
    return None


class WebBrowser:
    """Async-compatible Playwright Chromium wrapper isolated on a dedicated thread.

    Running sync_playwright on a single-worker executor avoids Windows SelectorEventLoop
    NotImplementedError when FastAPI runs under `uvicorn --reload`.
    """

    def __init__(self, timeout_ms: int = 20000, max_pages: int = 5, max_nav_steps: int = 8):
        self.timeout_ms = timeout_ms
        self.max_pages = max_pages
        self.max_nav_steps = max_nav_steps
        self._executor: Optional[ThreadPoolExecutor] = None
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None

    async def __aenter__(self) -> "WebBrowser":
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()

    def _start_sync(self) -> None:
        if self._browser is not None:
            return
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(
            headless=True,
            args=["--disable-dev-shm-usage", "--no-sandbox"],
        )

    def _close_sync(self) -> None:
        if self._browser is not None:
            self._browser.close()
            self._browser = None
        if self._playwright is not None:
            self._playwright.stop()
            self._playwright = None

    def _fetch_page_sync(self, url: str) -> PageContent:
        if self._browser is None:
            self._start_sync()

        context = self._browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 800},
        )
        page = context.new_page()
        page.set_default_timeout(self.timeout_ms)

        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
            # Wait briefly for JS-rendered content without failing if background polling keeps network busy.
            try:
                page.wait_for_load_state("networkidle", timeout=min(5000, self.timeout_ms))
            except PlaywrightTimeoutError:
                pass

            final_url = page.url or url
            final_valid, final_reason = validate_public_url(final_url, resolve_dns=False)
            if not final_valid:
                return PageContent(
                    url=url,
                    final_url=final_url,
                    title="",
                    text="",
                    success=False,
                    error=f"Redirected to disallowed URL: {final_reason}",
                )

            status_code = response.status if response else None
            html = page.content()
            author, published_date = extract_page_metadata(html)
            title, text, links = extract_readable_content(html, final_url)

            blocked_reason = _detect_access_block(title, text, status_code)
            if blocked_reason:
                return PageContent(
                    url=url,
                    final_url=final_url,
                    title=title or final_url,
                    text=text,
                    links=[],
                    success=False,
                    error=blocked_reason,
                    blocked_reason=blocked_reason,
                )

            if status_code is not None and status_code >= 400:
                return PageContent(
                    url=url,
                    final_url=final_url,
                    title=title or final_url,
                    text=text,
                    links=[],
                    success=False,
                    error=f"Website returned HTTP {status_code}.",
                )

            if not text.strip():
                return PageContent(
                    url=url,
                    final_url=final_url,
                    title=title or final_url,
                    text="",
                    links=links,
                    success=False,
                    error="Page loaded but contained no readable text.",
                )

            return PageContent(
                url=url,
                final_url=final_url,
                title=title or final_url,
                text=text,
                links=links,
                success=True,
                author=author,
                published_date=published_date,
            )

        except PlaywrightTimeoutError:
            return PageContent(
                url=url,
                final_url=url,
                title="",
                text="",
                success=False,
                error=f"Timed out after {self.timeout_ms} ms while loading page.",
            )
        except Exception as exc:
            err_detail = str(exc).strip() or type(exc).__name__
            return PageContent(
                url=url,
                final_url=url,
                title="",
                text="",
                success=False,
                error=f"Browser navigation failed: {err_detail}",
            )
        finally:
            page.close()
            context.close()

    async def start(self) -> None:
        if self._executor is None:
            self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="playwright")
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(self._executor, self._start_sync)

    async def close(self) -> None:
        if self._executor is not None:
            loop = asyncio.get_running_loop()
            try:
                await loop.run_in_executor(self._executor, self._close_sync)
            finally:
                self._executor.shutdown(wait=False)
                self._executor = None

    async def fetch_page(self, url: str) -> PageContent:
        """Open a single public URL in Chromium, wait for JS rendering, and extract text & links."""
        is_valid, reason = validate_public_url(url, resolve_dns=True)
        if not is_valid:
            return PageContent(
                url=url,
                final_url=url,
                title="",
                text="",
                success=False,
                error=reason,
            )

        if self._executor is None:
            await self.start()

        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._executor, self._fetch_page_sync, url)
